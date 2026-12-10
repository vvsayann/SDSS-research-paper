"""Audit the saved O/B SLAM fit and an ObsID-matched literature sample."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord
from astropy.io import fits
from scipy.ndimage import median_filter
from scipy.spatial import Delaunay

from slam.slam import Slam
from spectrum_reader import C_KMS, SpectrumReader
from train_b_stars import LABELS, PROJECT_ROOT, estimate_labels, read_spectra


LINES = {
    "Hdelta": 4102.89, "Hgamma": 4341.68, "HeI4471": 4472.74,
    "Hbeta": 4862.721, "HeI4922": 4923.30, "HeI5876": 5877.25,
    "Halpha": 6564.614, "HeI6678": 6680.00,
}
BALMER = ("Hdelta", "Hgamma", "Hbeta", "Halpha")
COLORS = {"B": "#285b8b", "O": "#ae4a35"}


def read_catalog(path):
    return pd.read_csv(path, dtype={"gaia_source_id": str, "obsid": int})


def coordinates(rows):
    return SkyCoord(rows.ra_deg.to_numpy(), rows.dec_deg.to_numpy(), unit="deg", frame="fk5")


def verify_reader(paths, wave):
    """Compare three real files to the original pre-reader training calculation."""
    for path in paths:
        data, header = fits.getdata(path, header=True)
        flux, ivar, observed_wave, and_mask, or_mask = data.astype(float)
        spec = SpectrumReader.read(path)
        for actual, expected in zip(
            (spec.flux, spec.inverse_variance, spec.wavelength, spec.and_mask, spec.or_mask),
            (flux, ivar, observed_wave, and_mask, or_mask),
        ):
            np.testing.assert_array_equal(actual, expected)
        rest = observed_wave / (1 + header["Z"])
        np.testing.assert_array_equal(spec.rest_wavelength(), rest)
        good = np.isfinite(flux) & np.isfinite(ivar) & (ivar > 0) & (or_mask == 0)
        resampled = np.interp(wave, rest[good], flux[good])
        valid = np.interp(wave, rest, good, left=0, right=0) == 1
        weight = np.interp(wave, rest, np.where(good, ivar, 0))
        continuum = median_filter(resampled, size=101, mode="nearest")
        valid &= np.isfinite(continuum) & (continuum > 0)
        expected_flux = np.divide(resampled, continuum, out=np.ones_like(wave), where=valid)
        expected_ivar = np.where(valid, weight * continuum**2, 0)
        actual_flux, actual_ivar = read_spectra([path], wave)
        np.testing.assert_array_equal(actual_flux[0], expected_flux)
        np.testing.assert_array_equal(actual_ivar[0], expected_ivar)
        print(f"Reader verified for {path.name}: {len(flux)} native pixels")


def normalized_native(spec):
    good = spec.good_pixels
    wave = spec.rest_wavelength()
    filled = np.interp(wave, wave[good], spec.flux[good])
    continuum = median_filter(filled, size=101, mode="nearest")
    return np.divide(filled, continuum, out=np.full_like(wave, np.nan), where=continuum > 0)


def core_offset(wave, flux, good, center):
    """Estimate a Balmer absorption minimum in the native grid within 6 A."""
    core = good & (np.abs(wave - center) <= 6) & np.isfinite(flux)
    if core.sum() < 5:
        return np.nan
    x, y = wave[core] - center, flux[core]
    a, b, constant = np.polyfit(x, y, 2)
    if a <= 0 or a * 36 < 0.008:
        return np.nan
    peak = -b / (2 * a)
    if abs(peak) > 4 or constant + b * peak + a * peak**2 > 0.96:
        return np.nan
    return peak * C_KMS / center


def inspect_spectra(paths, model):
    flux, ivar = read_spectra(paths, model.wave)
    with redirect_stdout(StringIO()):
        _, healed = model.heal_the_world(flux, ivar, **model.heal_kwargs)
    effective = (healed > 0) & (model.tr_ivar_scaler.transform(healed) >= 1)
    stats, profiles, masks = [], [], []
    for path, raw_weight, effective_weight in zip(paths, ivar, effective):
        spec = SpectrumReader.read(path)
        header = spec.header
        native_wave = spec.rest_wavelength()
        norm = normalized_native(spec)
        good = spec.good_pixels
        native_wcs = 10 ** (header["COEFF0"] + header["COEFF1"] * np.arange(len(norm)))
        row = {
            "obsid": int(header["OBSID"]), "designation": header["DESIG"], "mjd": header["MJD"],
            "fits_ra_deg": header["RA"], "fits_dec_deg": header["DEC"],
            "snrg": header["SNRG"], "snrr": header["SNRR"], "pipeline": header["VERSPIPE"],
            "slit": header["SLIT_MOD"], "zflag": header["ZFLAG"], "z_kms": header["Z"] * C_KMS,
            "zerr_kms": header["Z_ERR"] * C_KMS if header["Z_ERR"] >= 0 else np.nan,
            "helio_correction_kms": header["HELIO_RV"],
            "native_wcs_max_delta_A": np.max(np.abs(spec.wavelength - native_wcs)),
            "fit_pixels": effective_weight.sum(),
        }
        for name, center in LINES.items():
            native_core = np.abs(native_wave - center) <= 3
            grid_core = np.abs(model.wave - center) <= 3
            masks.append({
                "obsid": row["obsid"], "line": name,
                "native_core_pixels": native_core.sum(),
                "native_or_masked": np.count_nonzero(spec.or_mask[native_core] != 0),
                "native_and_masked": np.count_nonzero(spec.and_mask[native_core] != 0),
                "grid_core_pixels": grid_core.sum(),
                "reader_core_used": np.count_nonzero(raw_weight[grid_core]),
                "fit_core_used": np.count_nonzero(effective_weight[grid_core]),
            })
            if name in BALMER:
                row[f"{name}_residual_kms"] = core_offset(native_wave, norm, good, center)
        profiles.append((native_wave, norm, good, row))
        stats.append(row)
    return flux, ivar, pd.DataFrame(stats), profiles, pd.DataFrame(masks)


def training_plot(train, holdout, out):
    fig, ax = plt.subplots(figsize=(8.2, 5))
    ax.axvspan(train.loc[train.spectral_group == "B", "teff_K"].max() / 1000,
               train.loc[train.spectral_group == "O", "teff_K"].min() / 1000,
               color="#eeeeee", label="Temperature gap")
    for group, color in COLORS.items():
        fit = train[train.spectral_group == group]
        test = holdout[holdout.spectral_group == group]
        ax.scatter(fit.teff_K / 1000, fit.logg, s=29, color=color, alpha=0.8,
                   label=f"{group} training ({len(fit)})")
        ax.scatter(test.teff_K / 1000, test.logg, s=31, facecolors="none",
                   edgecolors=color, linewidths=1, label=f"{group} holdout ({len(test)})")
    ax.invert_yaxis()
    ax.set(xlabel="Effective temperature (kK)", ylabel="Surface gravity, log g (dex)",
           title="O/B SLAM training and holdout stars")
    ax.grid(color="#e0e4e8", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    fig.savefig(out / "training_teff_logg.png", dpi=200)
    plt.close(fig)


def line_plot(groups, path):
    count = len(groups)
    fig, axes = plt.subplots(count, 3, figsize=(11, count * 1.38 + 0.8), squeeze=False)
    for panels, (name, profiles) in zip(axes, groups.items()):
        for ax, line in zip(panels, ("HeI4471", "Hbeta", "Halpha")):
            center = LINES[line]
            for wave, flux, good, row in profiles:
                near = np.abs(wave - center) <= 35
                ax.plot(wave[near] - center, np.where(good[near], flux[near], np.nan),
                        linewidth=1.1, label=str(row["obsid"]))
                masked_wave = wave[near & ~good] - center
                ax.scatter(masked_wave, np.full(masked_wave.size, 0.06), marker="x", s=10,
                           color="#b52e2b", transform=ax.get_xaxis_transform())
            ax.axvline(0, color="#adb3bd", linewidth=0.75)
            ax.axhline(1, color="#adb3bd", linewidth=0.75, linestyle=":")
            ax.set_xlim(-35, 35)
            ax.tick_params(labelsize=8)
        panels[0].set_ylabel(name, fontsize=8)
        panels[-1].legend(frameon=False, fontsize=7, loc="best")
    for ax, title in zip(axes[0], ("He I 4471", "Hβ", "Hα")):
        ax.set_title(title)
    fig.supxlabel("Rest vacuum wavelength relative to line center (Å)")
    fig.tight_layout()
    fig.savefig(path, dpi=175)
    plt.close(fig)


def label_region(train, benchmark):
    covered = np.zeros(len(benchmark), dtype=bool)
    scale = np.array([1000, 1])
    for _, rows in train.groupby("spectral_group"):
        hull = Delaunay(rows[LABELS].to_numpy() / scale)
        covered |= hull.find_simplex(benchmark[LABELS].to_numpy() / scale) >= 0
    return covered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--training-dir", type=Path, default=PROJECT_ROOT / "data" / "OB_Spectra")
    parser.add_argument("--model", type=Path, default=PROJECT_ROOT / "ob_star_slam.joblib")
    parser.add_argument("--spectra-dir", type=Path, required=True,
                        help="directory with the benchmark and repeat-visit FITS files")
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "validation")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    catalog = read_catalog(args.training_dir / "fits_parameters_only.csv")
    holdout = pd.read_csv(args.model.with_suffix(".holdout.csv"))
    train = catalog[~catalog.star_id.isin(holdout.star_id)]
    model = Slam.load_dump(args.model)
    np.testing.assert_allclose(train[LABELS].to_numpy(), model.tr_labels, rtol=0, atol=1e-9)
    train_paths = [args.training_dir / name for name in train.filename]
    training_plot(train, holdout, args.out)

    manifests = PROJECT_ROOT / "validation"
    ref = read_catalog(manifests / "reference_stars.csv")
    repeat = pd.read_csv(manifests / "repeat_pairs.csv")
    candidates = pd.concat([ref[["obsid", "filename"]], repeat[["obsid", "filename"]]],
                           ignore_index=True).drop_duplicates("obsid")
    paths = [args.spectra_dir / name for name in candidates.filename]
    verify_reader([train_paths[0], train_paths[-1], paths[0]], model.wave)
    train_flux, train_ivar, train_quality, _, train_masks = inspect_spectra(train_paths, model)
    with redirect_stdout(StringIO()):
        stored_flux, stored_ivar = model.heal_the_world(train_flux, train_ivar, **model.heal_kwargs)
    np.testing.assert_array_equal(stored_flux, model.tr_flux)
    np.testing.assert_array_equal(stored_ivar, model.tr_ivar)
    train_quality = train[["obsid", "spectral_group", *LABELS]].merge(train_quality, on="obsid")
    train_quality.to_csv(args.out / "training_quality.csv", index=False)
    train_masks.to_csv(args.out / "training_core_masks.csv", index=False)
    flux, ivar, quality, profiles, masks = inspect_spectra(paths, model)
    np.testing.assert_array_equal(quality.obsid, candidates.obsid)
    quality[["estimated_teff_K", "estimated_logg"]] = estimate_labels(model, flux, ivar)
    masks.to_csv(args.out / "validation_core_masks.csv", index=False)

    benchmark = ref.merge(quality, on="obsid", validate="one_to_one")
    ref_coords = coordinates(benchmark)
    fits_coords = SkyCoord(benchmark.fits_ra_deg, benchmark.fits_dec_deg, unit="deg", frame="fk5")
    benchmark["reference_fits_arcsec"] = ref_coords.separation(fits_coords).arcsec
    if (benchmark.reference_fits_arcsec >= 2).any():
        raise ValueError("Benchmark catalog and FITS coordinates disagree")
    _, sep, _ = ref_coords.match_to_catalog_sky(coordinates(train))
    benchmark["nearest_training_arcsec"] = sep.arcsec
    if (sep.arcsec < 2).any() or benchmark.gaia_source_id.isin(train.gaia_source_id.dropna()).any():
        raise ValueError("Benchmark contains a training star")
    for label in LABELS:
        benchmark["delta_" + label] = benchmark["estimated_" + label] - benchmark[label]
    benchmark["in_group_label_hull"] = label_region(train, benchmark)
    benchmark["within_fit_snrg_range"] = benchmark.snrg.between(train_quality.snrg.min(),
                                                               train_quality.snrg.max())
    benchmark.to_csv(args.out / "benchmark_results.csv", index=False, float_format="%.6f")

    repeated = repeat.merge(quality, on="obsid", validate="one_to_one")
    if repeated.groupby("pair").designation.nunique().ne(1).any():
        raise ValueError("Repeat visits disagree on FITS designation")
    repeated["star_seen_in_training"] = repeated.designation.isin(train_quality.designation)
    repeated["visit_seen_in_training"] = repeated.obsid.isin(train_quality.obsid)
    repeated.to_csv(args.out / "repeat_visit_results.csv", index=False, float_format="%.6f")
    by_obsid = {p[3]["obsid"]: p for p in profiles}
    plot_groups = {str(row.obsid): [by_obsid[row.obsid]] for row in ref.itertuples()}
    plot_groups.update({f"Repeat {key}": [by_obsid[obsid] for obsid in group.obsid]
                        for key, group in repeated.groupby("pair")})
    line_plot(plot_groups, args.out / "line_review.png")

    review = pd.read_csv(manifests / "review_spectra.csv")
    review_paths = [args.spectra_dir / name for name in review.filename]
    _, _, review_quality, review_profiles, _ = inspect_spectra(review_paths, model)
    np.testing.assert_array_equal(review_quality.obsid, review.obsid)
    line_plot({row.description: [profile] for row, profile in zip(review.itertuples(), review_profiles)},
              args.out / "emission_binary_review.png")


if __name__ == "__main__":
    main()
