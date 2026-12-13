"""Train SLAM on the local labeled LAMOST sample and estimate stellar labels."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import median_filter
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from label_calibration import PROVENANCE, apply_calibration
from slam.slam import Slam
from spectral_domain import MIN_LOGG, MIN_SNRG, SPLIT_TEMPERATURE_K, SpectralDomain, snrg_value
from spectrum_reader import C_KMS, SpectrumReader
from tlusty_grid import FitOptions, OpticalGrid, RV_GRID


PROJECT_ROOT = Path(__file__).resolve().parent
LABELS = ["teff_K", "logg"]


def read_spectra(paths, wave):
    """Return continuum-normalized spectra on the model's rest-frame grid."""
    fluxes, inverse_variances = zip(
        *(normalize_spectrum(SpectrumReader.read(path), wave) for path in paths)
    )
    return np.stack(fluxes), np.stack(inverse_variances)


def normalize_spectrum(spectrum, wave):
    flux, ivar = spectrum.flux, spectrum.inverse_variance
    rest_wave = spectrum.rest_wavelength()
    good = spectrum.good_pixels
    return normalize_pixels(rest_wave, flux, ivar, good, wave, spectrum.path)


def normalize_pixels(rest_wave, flux, ivar, good, wave, path):
    if np.count_nonzero(good) < 2:
        raise ValueError(f"{path}: too few usable input pixels")

    # Fill gaps for continuum estimation and give those pixels zero weight.
    resampled = np.interp(wave, rest_wave[good], flux[good])
    valid = np.interp(wave, rest_wave, good, left=0, right=0) == 1
    weight = np.interp(wave, rest_wave, np.where(good, ivar, 0.0))
    continuum = median_filter(resampled, size=101, mode="nearest")
    valid &= np.isfinite(continuum) & (continuum > 0)
    if np.count_nonzero(valid) < wave.size // 2:
        raise ValueError(f"{path}: fewer than half the model pixels are usable")

    normalized = np.divide(resampled, continuum, out=np.ones_like(wave), where=valid)
    return normalized, np.where(valid, weight * continuum**2, 0.0)


def matched_templates(grid, spectrum, wave, rv):
    """Shift before detector sampling, then apply the visit's gaps and continuum filter."""
    rest = spectrum.rest_wavelength()
    beta = rv / C_KMS
    query = rest / np.sqrt((1 + beta) / (1 - beta))
    good = spectrum.good_pixels
    ivar = spectrum.inverse_variance
    values = np.empty((len(grid.templates), len(wave)))
    for index, template in enumerate(grid.templates):
        signal = np.interp(query, grid.wave, template)
        values[index], _ = normalize_pixels(rest, signal, ivar, good, wave, spectrum.path)
    return values


def prepare_visit(grid, spectrum, wave):
    return grid.for_visit(wave, lambda rv: matched_templates(grid, spectrum, wave, rv))


def fit_labels(model, flux, ivar):
    initial = model.predict_labels_quick(flux, ivar, n_jobs=1)
    return model.predict_labels_multi(initial, flux, ivar, n_jobs=1)


def estimate_labels(model, flux, ivar):
    """Return raw estimates for internal model diagnostics and benchmarks."""
    estimated = fit_labels(model, flux, ivar)
    if not np.isfinite(estimated).all():
        raise ValueError("SLAM could not estimate finite labels for the input spectra.")
    return estimated


JOINT_OPTIONS = FitOptions(local_continuum=True)
JOINT_WAVE = np.arange(3900.0, 6801.0, 2.0)
JOINT_CHI2_LIMIT = 41.319287297429234


def joint_flag(fit, snrg):
    """Frozen primary flag, in precedence order, for a completed joint fit."""
    group = "B" if fit.teff_K < SPLIT_TEMPERATURE_K else "O"
    if not np.isfinite(snrg) or snrg < MIN_SNRG[group]:
        return "low or missing S/N"
    if abs(fit.residual_rv_kms) >= RV_GRID[-1]:
        return "velocity boundary"
    if fit.at_boundary:
        return "atmosphere boundary"
    if not np.isfinite(fit.reduced_chi2) or fit.reduced_chi2 > JOINT_CHI2_LIMIT:
        return "residual limit"
    return "accepted"


def joint_prediction(path, grid):
    if grid is None:
        return None, "TLUSTY grid unavailable"
    try:
        spectrum = SpectrumReader.read(path)
        flux, weights = normalize_spectrum(spectrum, JOINT_WAVE)
        visit = prepare_visit(grid, spectrum, JOINT_WAVE)
        fit = visit.fit(JOINT_WAVE, flux, weights, options=JOINT_OPTIONS)
    except (ValueError, OSError) as error:
        return None, f"joint fit unavailable: {error}"
    flag = joint_flag(fit, snrg_value(spectrum.header))
    if flag != "accepted":
        return None, flag
    return (fit.teff_K, fit.logg), f"matched joint TLUSTY/SYNSPEC, reduced chi2 = {fit.reduced_chi2:.2f}"


def route_lamost(model, paths, grid=None):
    """Experimental joint route. The model argument is retained for caller compatibility."""
    return [joint_prediction(path, grid) for path in paths]


def historical_route(model, paths, grid=None, *, match_templates=True):
    """Return labels and routing status in input order."""
    gate = SpectralDomain(model)
    results = []
    fast_indices, fast_fluxes, fast_weights = [], [], []
    for path in paths:
        spectrum = SpectrumReader.read(path)
        snrg = snrg_value(spectrum.header)
        low_snrg = not np.isfinite(snrg) or snrg < min(MIN_SNRG.values())
        if low_snrg and grid is None:
            results.append((None, "low or missing g-band S/N"))
            continue
        try:
            flux, weight = normalize_spectrum(spectrum, model.wave)
        except ValueError as error:
            results.append((None, str(error)))
            continue
        decision = gate.assess(flux, weight, snrg)
        visit = grid
        if grid is not None and match_templates:
            visit = prepare_visit(grid, spectrum, model.wave)
        low_gravity = visit is not None and visit.suggests_low_gravity(model.wave, flux, weight)
        if decision.status == "in domain" and not low_gravity and not low_snrg:
            fast_indices.append(len(results))
            fast_fluxes.append(flux)
            fast_weights.append(weight)
            results.append((None, "nonfinite AstroSLAM fit"))
        elif grid is not None and (low_gravity or (decision.status == "out of domain" and not low_snrg)):
            try:
                physical = visit.fit(model.wave, flux, weight)
            except ValueError as error:
                results.append((None, f"grid fit unavailable: {error}"))
                continue
            if physical.at_boundary:
                results.append((None, "best physical fit lies on the grid boundary"))
            elif low_snrg:
                results.append((None, "low or missing g-band S/N for the physical fit"))
            elif low_gravity and physical.logg >= MIN_LOGG:
                results.append((None, "low-gravity line profiles disagree with the physical fit"))
            elif physical.teff_K < SPLIT_TEMPERATURE_K and snrg < MIN_SNRG["B"]:
                results.append((None, "g-band S/N below the B-star limit for the physical fit"))
            else:
                quality_failure = visit.quality_failure(physical, model.wave, flux, weight)
                if quality_failure:
                    results.append((None, quality_failure))
                else:
                    reason = "low-gravity line profiles" if low_gravity else "out of domain"
                    results.append(((physical.teff_K, physical.logg),
                                    f"TLUSTY/SYNSPEC ({reason}), reduced chi2 = {physical.reduced_chi2:.2f}"))
        else:
            detail = decision.status
            if low_snrg:
                detail = "low or missing g-band S/N"
            elif decision.status == "out of domain":
                detail = "out of domain, no optical grid supplied"
            results.append((None, detail))
    if fast_indices:
        labels = fit_labels(model, np.stack(fast_fluxes), np.stack(fast_weights))
        for index, pair in zip(fast_indices, labels, strict=True):
            if np.isfinite(pair).all():
                results[index] = (tuple(pair), "AstroSLAM")
    return results


def predict_lamost(model, paths, grid=None):
    """Return a pair of labels or None for each spectrum, preserving input order."""
    return [labels for labels, _ in route_lamost(model, paths, grid)]


def train(data_dir, model_path, overwrite, calibration_overlap=None):
    if model_path.exists() and not overwrite:
        raise FileExistsError(f"{model_path} already exists. Use --overwrite to retrain.")

    catalog = pd.read_csv(data_dir / "fits_parameters_only.csv")
    labels = catalog[LABELS].to_numpy(dtype=float)
    if not np.isfinite(labels).all() or catalog["star_id"].isna().any():
        raise ValueError("Every training row needs finite labels and a star_id.")

    wave = np.arange(3900.0, 6801.0, 2.0)
    flux, ivar = read_spectra((data_dir / name for name in catalog["filename"]), wave)
    if "spectral_group" in catalog:
        stars = catalog[["star_id", "spectral_group"]].drop_duplicates()
        if stars["star_id"].duplicated().any():
            raise ValueError("A star_id must have a single spectral_group.")
        train_stars, test_stars = train_test_split(
            stars, test_size=0.2, random_state=42, stratify=stars["spectral_group"]
        )
        train_rows = np.flatnonzero(catalog["star_id"].isin(train_stars["star_id"]))
        test_rows = np.flatnonzero(catalog["star_id"].isin(test_stars["star_id"]))
    else:
        split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        train_rows, test_rows = next(split.split(flux, groups=catalog["star_id"]))
    sources = set(catalog.get("parameter_reference", []))
    if calibration_overlap is not None:
        if not {PROVENANCE, "2021ApJS..257...54G"}.issubset(sources):
            raise ValueError("The HotPayne-to-Guo correction requires a mixed training catalog.")
        overlap = pd.read_csv(calibration_overlap)
        train_ids = catalog.iloc[train_rows].obsid
        training_matches = overlap[overlap.obsid.isin(train_ids)]
        catalog, calibration = apply_calibration(catalog, training_matches)
        labels = catalog[LABELS].to_numpy(dtype=float)
        print(f"Aligned HotPayne labels using {len(training_matches)} training-only matches.")
        print(calibration.to_string(index=False))
    model = Slam(wave, flux[train_rows], ivar[train_rows], labels[train_rows])
    if "spectral_group" in catalog and catalog.spectral_group.isin(MIN_SNRG).all():
        model.tr_spectral_groups = catalog.iloc[train_rows].spectral_group.to_numpy()
    model.train_pixels(method="simple", C=2.0, epsilon=0.1, gamma=1.0,
                       cv=1, n_jobs=1, verbose=0)

    test_flux, test_ivar = flux[test_rows], ivar[test_rows]
    reconstructed = model.predict_spectra(labels[test_rows], n_jobs=1)
    valid = test_ivar > 0
    flux_rmse = np.sqrt(np.mean((reconstructed[valid] - test_flux[valid])**2))
    estimated = estimate_labels(model, test_flux, test_ivar)
    teff_mae, logg_mae = np.abs(estimated - labels[test_rows]).mean(axis=0)
    if not np.isfinite([flux_rmse, teff_mae, logg_mae]).all():
        raise ValueError("Held-out evaluation returned a non-finite metric.")

    print(f"Training spectra: {len(train_rows)} | Held-out spectra: {len(test_rows)}")
    print(f"Held-out normalized flux RMSE: {flux_rmse:.4f}")
    print(f"Held-out label MAE: Teff {teff_mae:,.0f} K | log g {logg_mae:.3f} dex")
    if "spectral_group" in catalog:
        held_out = catalog.iloc[test_rows][["filename", "star_id", "spectral_group", *LABELS]].copy()
        held_out[["estimated_teff_K", "estimated_logg"]] = estimated
        for group, rows in held_out.groupby("spectral_group"):
            teff_error = (rows["estimated_teff_K"] - rows["teff_K"]).abs().mean()
            logg_error = (rows["estimated_logg"] - rows["logg"]).abs().mean()
            print(f"{group} holdout ({len(rows)}): Teff MAE {teff_error:,.0f} K | "
                  f"log g MAE {logg_error:.3f} dex")
        held_out.to_csv(model_path.with_suffix(".holdout.csv"), index=False)

    model.save_dump(model_path, overwrite=overwrite, compress=3)
    print(f"Saved model to {model_path.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data" / "OB_Spectra")
    parser.add_argument("--model", type=Path, default=PROJECT_ROOT / "ob_star_slam.joblib")
    parser.add_argument("--overwrite", action="store_true", help="replace the saved model")
    parser.add_argument("--predict", type=Path, nargs="+", metavar="FITS",
                        help="load the model and estimate labels for these LAMOST FITS files")
    parser.add_argument("--grid", type=Path,
                        help="matched joint grid (default data/optical_tlusty.npz)")
    parser.add_argument("--calibration-overlap", type=Path,
                        help="opt in to the experimental HotPayne-to-Guo correction using this overlap CSV")
    args = parser.parse_args()

    try:
        if args.predict:
            default_grid = PROJECT_ROOT / "data" / "optical_tlusty.npz"
            grid = OpticalGrid.load(args.grid or default_grid) if args.grid or default_grid.is_file() else None
            predictions = route_lamost(None, args.predict, grid)
            for path, (prediction, method) in zip(args.predict, predictions, strict=True):
                if prediction is None:
                    print(f"{path.name}: unreliable ({method})")
                    continue
                teff, logg = prediction
                print(f"{path.name}: Teff = {teff:,.0f} K, log g = {logg:.3f} dex ({method})")
        else:
            train(args.data_dir, args.model, args.overwrite, args.calibration_overlap)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
