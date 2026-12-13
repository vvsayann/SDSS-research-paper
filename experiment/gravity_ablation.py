"""Compare one physical-fit change at a time on a star-level development split."""

import argparse
from dataclasses import asdict
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from followup_validation import index_local_cache
from slam.slam import Slam
from spectral_domain import MIN_LOGG
from spectrum_reader import SpectrumReader
from tlusty_grid import FitOptions, OpticalGrid
from train_b_stars import PROJECT_ROOT, normalize_spectrum, route_lamost
from validate_tlusty_grid import calibrate_screen


TOLERANCE_DEX = 0.30
DEVELOPMENT_GAIA_SOURCE_IDS = {"2034191142438867072"}  # ObsID 573916070
VARIANTS = {
    "R1800 only": FitOptions(rotation=False),
    "R1800 + rotation": FitOptions(),
    "local continuum": FitOptions(local_continuum=True),
    "masked Balmer cores": FitOptions(local_continuum=True, mask_cores=True),
    "helium temperature first": FitOptions(local_continuum=True, mask_cores=True, helium_temperature=True),
}


def _historical_coverage_split(rows):
    if rows.gaia_source_id.duplicated().any():
        raise ValueError("Coverage requires one visit per Gaia star.")
    ordered = rows.sort_values("obsid")
    development, holdout = train_test_split(ordered, test_size=1 / 3, random_state=208,
                                            stratify=ordered.logg < MIN_LOGG)
    return development, holdout


def coverage_split(rows):
    development, holdout = _historical_coverage_split(rows)
    promoted = holdout.gaia_source_id.astype(str).isin(DEVELOPMENT_GAIA_SOURCE_IDS)
    return pd.concat([development, holdout[promoted]]), holdout[~promoted]


def run_ablations(rows, split, grid, wave, cache):
    results = []
    for row in rows.itertuples():
        spectrum = SpectrumReader.read(cache[row.obsid])
        flux, weights = normalize_spectrum(spectrum, wave)
        for variant, options in VARIANTS.items():
            result = dict(obsid=row.obsid, sample=split, variant=variant, reference_teff_K=row.teff_K,
                          reference_logg=row.logg, snrg=spectrum.header.get("SNRG"))
            try:
                fitted = grid.fit(wave, flux, weights, options=options)
                result.update(asdict(fitted), delta_logg=fitted.logg - row.logg,
                              fit_status="boundary" if fitted.at_boundary else "fitted")
            except ValueError as error:
                result.update(fit_status=str(error))
            results.append(result)
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=PROJECT_ROOT / "data" / "LAMOST_cache")
    parser.add_argument("--model", type=Path, default=PROJECT_ROOT / "ob_star_slam.joblib")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "validation")
    parser.add_argument("--evaluate-holdout", action="store_true")
    parser.add_argument("--candidate-grid", type=Path, help="Save the locked experimental fitter to a new NPZ.")
    args = parser.parse_args()
    if args.candidate_grid and (not args.evaluate_holdout or args.candidate_grid.exists()):
        parser.error("--candidate-grid requires --evaluate-holdout and a new output path.")
    grid = OpticalGrid.load(args.grid)
    model = Slam.load_dump(args.model)
    cache = index_local_cache(args.cache)
    coverage = pd.read_csv(PROJECT_ROOT / "validation" / "coverage_archive_candidates.csv", dtype={"gaia_source_id": str})
    frozen = pd.read_csv(PROJECT_ROOT / "validation" / "benchmark_results.csv", dtype={"gaia_source_id": str})
    if set(coverage.gaia_source_id) & set(frozen.gaia_source_id):
        raise ValueError("Coverage and frozen benchmark must be disjoint by Gaia source ID.")
    development, holdout = coverage_split(coverage)
    splits = {"development": development}
    if args.evaluate_holdout:
        splits.update(holdout=holdout, frozen=frozen)
    dev_results = run_ablations(development, "development", grid, model.wave, cache)
    if args.candidate_grid:
        qualified = dev_results[(dev_results.variant == "helium temperature first")
                                & (dev_results.reference_logg < MIN_LOGG)
                                & (dev_results.fit_status == "fitted")
                                & (dev_results.delta_logg.abs() <= TOLERANCE_DEX + 1e-12)]
        grid.fit_options = VARIANTS["helium temperature first"]
        grid.max_reduced_chi2 = float(qualified.reduced_chi2.quantile(0.95))
        grid.low_gravity_screen = calibrate_screen(development, model, cache)
        grid.save(args.candidate_grid)
        print(f"Locked reduced chi-square ceiling: {grid.max_reduced_chi2:.3f}", flush=True)
    results = pd.concat([dev_results, *(run_ablations(rows, part, grid, model.wave, cache)
                                       for part, rows in splits.items() if part != "development")], ignore_index=True)
    results.to_csv(args.output / "gravity_ablation_per_star.csv", index=False)
    results["absolute_error"] = results.delta_logg.abs()
    results["within_tolerance"] = results.absolute_error.le(TOLERANCE_DEX + 1e-12) & results.fit_status.eq("fitted")
    summaries = []
    for subset, measured in (("all", results), ("low gravity", results[results.reference_logg < MIN_LOGG])):
        summary = measured.groupby(["sample", "variant"], sort=False).agg(
            stars=("obsid", "size"), available=("delta_logg", "count"), mae_logg=("absolute_error", "mean"),
            within_tolerance=("within_tolerance", "sum"),
        ).reset_index()
        summary.insert(2, "subset", subset)
        summaries.append(summary)
    table = pd.concat(summaries, ignore_index=True)
    table.to_csv(args.output / "gravity_ablation_summary.csv", index=False)
    print(table.to_string(index=False), flush=True)
    if args.candidate_grid:
        test = pd.concat([holdout.assign(sample="holdout"), frozen.assign(sample="frozen")], ignore_index=True)
        fitted = route_lamost(model, [cache[obsid] for obsid in test.obsid], grid)
        per_star = test[["sample", "obsid", "teff_K", "logg"]].rename(columns={"teff_K": "reference_teff_K",
                                                                              "logg": "reference_logg"})
        per_star["estimated_teff_K"] = [labels[0] if labels is not None else None for labels, _ in fitted]
        per_star["estimated_logg"] = [labels[1] if labels is not None else None for labels, _ in fitted]
        per_star["status"] = [status for _, status in fitted]
        error = pd.to_numeric(per_star.estimated_logg) - per_star.reference_logg
        per_star["delta_logg"] = error
        per_star["within_tolerance_or_flagged"] = error.isna() | error.abs().le(TOLERANCE_DEX + 1e-12)
        per_star.to_csv(args.output / "gravity_release_per_star.csv", index=False)
        print(per_star.to_string(index=False))


if __name__ == "__main__":
    main()
