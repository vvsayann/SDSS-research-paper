"""Compare a compiled optical grid with the frozen LAMOST benchmark."""

import argparse
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

from followup_validation import index_local_cache
from low_gravity_screen import LowGravityScreen, line_depths
from slam.slam import Slam
from spectral_domain import MIN_LOGG, SpectralDomain, snrg_value
from spectrum_reader import SpectrumReader
from tlusty_grid import OpticalGrid
from train_b_stars import PROJECT_ROOT, normalize_spectrum, route_lamost


def calibrate_screen(reference, model, cache):
    features = []
    for row in reference.itertuples():
        flux, weights = normalize_spectrum(SpectrumReader.read(cache[row.obsid]), model.wave)
        features.append(line_depths(model.wave, flux, weights))
    features = np.array(features)
    valid = np.isfinite(features).all(axis=1)
    features, target = features[valid], (reference.logg.to_numpy() < MIN_LOGG)[valid]
    classifier = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))
    folds = StratifiedKFold(5, shuffle=True, random_state=1)
    scores = cross_val_predict(classifier, features, target, cv=folds, method="predict_proba")[:, 1]
    # Limit false positives using out-of-fold scores from the coverage sample.
    threshold = max(0.5, np.quantile(scores[~target], 0.9, method="higher"))
    predicted = scores >= threshold
    print(f"Screen cross-validation flagged {sum(predicted & target)}/{sum(target)} low-gravity stars "
          f"and {sum(predicted & ~target)}/{sum(~target)} other stars at threshold {threshold:.3f}.")
    steps = classifier.fit(features, target).named_steps
    scale, fit = steps["standardscaler"], steps["logisticregression"]
    coefficients = fit.coef_[0] / scale.scale_
    intercept = float(fit.intercept_[0] - scale.mean_ @ coefficients)
    return LowGravityScreen(coefficients, intercept, float(threshold))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--source", required=True, help="Provenance of the compiled grid.")
    parser.add_argument("--cache", type=Path, default=PROJECT_ROOT / "data" / "LAMOST_cache")
    parser.add_argument("--model", type=Path, default=PROJECT_ROOT / "ob_star_slam.joblib")
    parser.add_argument("--benchmark", type=Path, default=PROJECT_ROOT / "validation" / "benchmark_results.csv")
    parser.add_argument("--screen-calibration", type=Path, help="Disjoint coverage CSV with ObsID and published logg.")
    parser.add_argument("--screen-grid", type=Path, help="Save the grid with the calibrated screen to a new NPZ file.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.screen_grid and (not args.screen_calibration or args.screen_grid.exists()):
        parser.error("--screen-grid requires --screen-calibration and a new output file.")

    grid = OpticalGrid.load(args.grid)
    model = Slam.load_dump(args.model)
    gate = SpectralDomain(model)
    cache = index_local_cache(args.cache)
    benchmark = pd.read_csv(args.benchmark, dtype={"gaia_source_id": str})
    if args.screen_calibration:
        reference = pd.read_csv(args.screen_calibration, dtype={"gaia_source_id": str})
        for identity in ("obsid", "gaia_source_id"):
            if reference[identity].duplicated().any() or reference[identity].isin(benchmark[identity]).any():
                parser.error(f"Screen calibration needs one row per star disjoint from the benchmark ({identity}).")
        grid.low_gravity_screen = calibrate_screen(reference, model, cache)
        if args.screen_grid:
            grid.save(args.screen_grid)
    results = []
    for row in benchmark.itertuples():
        path = cache[row.obsid]
        spectrum = SpectrumReader.read(path)
        flux, weight = normalize_spectrum(spectrum, model.wave)
        fitted = grid.fit(model.wave, flux, weight)
        low_gravity = grid.suggests_low_gravity(model.wave, flux, weight)
        decision = gate.assess(flux, weight, snrg_value(spectrum.header)).status
        if low_gravity or decision == "out of domain":
            _, route = route_lamost(model, [path], grid)[0]
        else:
            route = "AstroSLAM" if decision == "in domain" else decision
        results.append({
            "obsid": row.obsid,
            "reference_teff_K": row.teff_K,
            "reference_logg": row.logg,
            "astroslam_logg": row.estimated_logg,
            "low_gravity_line_profiles": low_gravity,
            **asdict(fitted),
            "delta_logg": fitted.logg - row.logg,
            "route": route,
            "source": args.source,
        })

    table = pd.DataFrame(results)
    table.to_csv(args.output, index=False)
    print(table[["obsid", "reference_logg", "logg", "delta_logg", "at_boundary", "route"]].to_string(index=False))


if __name__ == "__main__":
    main()
