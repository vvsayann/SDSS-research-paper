"""Estimate a temperature-dependent HotPayne-to-Guo calibration."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord


PROVENANCE = "2022A&A...662A..66X"
LABEL_PAIRS = [("teff_K", "teff"), ("logg", "logg")]


def temperature_axis(teff):
    return (np.asarray(teff) - 20000.0) / 10000.0


def fit_calibration(matches):
    """Choose a linear or quadratic curve using exact-match leave-one-out errors."""
    if len(matches) < 6 or matches.obsid.duplicated().any():
        raise ValueError("Expected at least six distinct exact ObsID matches.")
    teff = matches.hotpayne_teff_K.to_numpy(float)
    if not np.isfinite(matches[["hotpayne_teff_K", "hotpayne_logg", "guo_teff_K", "guo_logg"]]).all().all():
        raise ValueError("Calibration labels must be finite.")
    x = temperature_axis(teff)
    coefficients, scores = [], []
    for label, short in LABEL_PAIRS:
        delta = (matches[f"guo_{label}"] - matches[f"hotpayne_{label}"]).to_numpy()
        residuals = {}
        for degree in (1, 2):
            errors = []
            for index in range(len(x)):
                keep = np.arange(len(x)) != index
                lo, hi = x[keep].min(), x[keep].max()
                fit = np.polynomial.polynomial.polyfit(x[keep], delta[keep], degree)
                prediction = np.polynomial.polynomial.polyval(np.clip(x[index], lo, hi), fit)
                errors.append(prediction - delta[index])
            residuals[degree] = np.asarray(errors)
        degree = min(residuals, key=lambda key: np.mean(residuals[key]**2))
        coefficients.append(np.polynomial.polynomial.polyfit(x, delta, degree))
        err = residuals[degree]
        scores.append({"label": short, "n_matches": len(matches), "degree": degree,
                       "raw_mae": np.mean(abs(delta)), "cv_mae": np.mean(abs(err)),
                       "raw_rmse": np.sqrt(np.mean(delta**2)), "cv_rmse": np.sqrt(np.mean(err**2))})
    return coefficients, (float(teff.min()), float(teff.max())), pd.DataFrame(scores)


def apply_calibration(catalog, matches):
    coefficients, (low, high), scores = fit_calibration(matches)
    corrected = catalog.copy()
    use = corrected.parameter_reference.eq(PROVENANCE)
    corrected["original_teff_K"] = corrected.teff_K
    corrected["original_logg"] = corrected.logg
    corrected["label_scale"] = "original published scale"
    corrected["temperature_outside_calibration"] = False
    temperatures = corrected.loc[use, "teff_K"].to_numpy(float)
    corrected.loc[use, "temperature_outside_calibration"] = (temperatures < low) | (temperatures > high)
    axis = temperature_axis(np.clip(temperatures, low, high))
    for (label, _), fit in zip(LABEL_PAIRS, coefficients, strict=True):
        corrected.loc[use, label] = corrected.loc[use, label] + np.polynomial.polynomial.polyval(axis, fit)
    corrected.loc[use, "label_scale"] = "Guo-aligned estimate from HotPayne"
    guo = corrected.parameter_reference.eq("2021ApJS..257...54G")
    corrected.loc[guo, "label_scale"] = "Published Guo"
    return corrected, scores


def compare_independent(catalog, reference):
    b = catalog[catalog.parameter_reference.eq(PROVENANCE)].copy()
    if reference.reference_id.duplicated().any():
        raise ValueError("Use a single independent reference row per star.")
    r_coords = SkyCoord(reference.ra_deg.to_numpy(), reference.dec_deg.to_numpy(), unit="deg")
    b_coords = SkyCoord(b.ra_deg.to_numpy(), b.dec_deg.to_numpy(), unit="deg")
    index, sep, _ = r_coords.match_to_catalog_sky(b_coords)
    keep = (sep.arcsec <= 2) & b.iloc[index].gaia_source_id.reset_index(drop=True).eq(
        reference.gaia_source_id.reset_index(drop=True)
    )
    comparison = reference[keep.to_numpy()].reset_index(drop=True).rename(columns={
        "teff_K": "independent_teff_K", "logg": "independent_logg",
    })
    if len(comparison) != comparison.gaia_source_id.nunique():
        raise ValueError("Independent reference identities must be unique.")
    matched = b.iloc[index[keep.to_numpy()]]
    comparison["comparison_sep_arcsec"] = sep.arcsec[keep.to_numpy()]
    for label, _ in LABEL_PAIRS:
        comparison[f"raw_error_{label}"] = (
            matched[f"original_{label}"].to_numpy() - comparison[f"independent_{label}"]
        )
        comparison[f"corrected_error_{label}"] = (
            matched[label].to_numpy() - comparison[f"independent_{label}"]
        )
    return comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--overlap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--independent", type=Path,
                        help="CSV with reference_id, gaia_source_id, ra_deg, dec_deg, teff_K, logg.")
    args = parser.parse_args()
    catalog = pd.read_csv(args.catalog, dtype={"gaia_source_id": str})
    matches = pd.read_csv(args.overlap)
    corrected, scores = apply_calibration(catalog, matches)
    args.output.mkdir(parents=True, exist_ok=True)
    corrected.to_csv(args.output / "guo_aligned_catalog.csv", index=False)
    scores.to_csv(args.output / "label_calibration_scores.csv", index=False)
    print(scores.to_string(index=False))
    if args.independent:
        reference = pd.read_csv(args.independent, dtype={"gaia_source_id": str})
        comparison = compare_independent(corrected, reference)
        comparison.to_csv(args.output / "label_calibration_independent.csv", index=False)
        print(f"Matched {len(comparison)} independent reference stars.")


if __name__ == "__main__":
    main()
