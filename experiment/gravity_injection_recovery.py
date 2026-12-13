"""Measure gravity recovery through the locked LAMOST prediction route."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from astropy.io import fits
import numpy as np
import pandas as pd
from scipy.ndimage import median_filter

from gravity_ablation import TOLERANCE_DEX
from slam.slam import Slam
from spectral_domain import MIN_LOGG, snrg_value
from spectrum_reader import SpectrumReader
from tlusty_grid import OpticalGrid
from train_b_stars import PROJECT_ROOT, normalize_spectrum, historical_route


SEED = 208874
TARGET_TEFF = 16401.0
TARGET_LOGG = 3.10
NOISE_DONORS = {"low": 469312219, "middle": 409714038, "high": 469012237}


def target_profile(grid, rotation):
    """Interpolate four atmosphere profiles around the diagnosed star's catalog labels."""
    temperatures = [16000.0, 17000.0]
    gravities = [3.0, 3.25]
    columns = []
    for temperature in temperatures:
        rows = (grid.teff == temperature) & (grid.vsini == rotation)
        lower, upper = (grid.templates[rows & (grid.logg == gravity)][0] for gravity in gravities)
        fraction = (TARGET_LOGG - gravities[0]) / np.diff(gravities)[0]
        columns.append(lower + fraction * (upper - lower))
    fraction = (TARGET_TEFF - temperatures[0]) / np.diff(temperatures)[0]
    return columns[0] + fraction * (columns[1] - columns[0])


def injection_profiles(grid):
    for index in np.flatnonzero(grid.logg < MIN_LOGG):
        teff, logg, rotation = grid.teff[index], grid.logg[index], grid.vsini[index]
        t_slice, g_slice = grid.teff[grid.logg == logg], grid.logg[grid.teff == teff]
        boundary = teff in (t_slice.min(), t_slice.max()) or logg in (g_slice.min(), g_slice.max())
        yield ("grid", teff, logg, rotation, boundary), grid.templates[index]
    for rotation in np.unique(grid.vsini):
        yield ("573916070 analog", TARGET_TEFF, TARGET_LOGG, rotation, None), target_profile(grid, rotation)


def off_grid_profiles(grid):
    """Cover adjacent atmosphere cells without extrapolating past missing corners."""
    temperatures = np.unique(grid.teff[grid.logg < MIN_LOGG])
    gravities = np.unique(grid.logg[grid.logg <= MIN_LOGG])
    rotations = np.unique(grid.vsini)
    indices = {(t, g, v): index for index, (t, g, v) in enumerate(zip(grid.teff, grid.logg, grid.vsini, strict=True))}
    for t1, t2 in zip(temperatures[:-1], temperatures[1:], strict=True):
        for g1, g2 in zip(gravities[:-1], gravities[1:], strict=True):
            corners = [(t, g) for t in (t1, t2) for g in (g1, g2)
                       if all((t, g, v) in indices for v in rotations)]
            if len(corners) < 3:
                continue
            # A rectangle midpoint is bilinear and a triangle centroid is barycentric.
            teff, logg = np.mean(corners, axis=0)
            for rotation in rotations:
                rows = [indices[t, g, rotation] for t, g in corners]
                yield ("off-grid", teff, logg, rotation, None), grid.templates[rows].mean(axis=0)
                if len(corners) == 4 and g2 == MIN_LOGG:
                    # Also probe nearer the low-gravity routing boundary.
                    logg_near_cut = g1 * 0.25 + g2 * 0.75
                    profile = np.average(grid.templates[rows], axis=0, weights=[1, 3, 1, 3])
                    yield ("off-grid", teff, logg_near_cut, rotation, None), profile


def injected_spectra(source_grid, donor, replicates, *, historical):
    rest_wave = donor.rest_wavelength()
    good = donor.good_pixels
    interpolated = np.interp(rest_wave, rest_wave[good], donor.flux[good])
    continuum = median_filter(interpolated, size=101, mode="nearest")
    usable = good & (continuum > 0) & (rest_wave >= source_grid.wave[0]) & (rest_wave <= source_grid.wave[-1])
    # Work in continuum units so donor absorption is absent, retaining its relative noise.
    ivar = np.where(usable, donor.inverse_variance * continuum**2, 0)
    sigma = np.sqrt(np.divide(1.0, ivar, out=np.zeros_like(ivar), where=usable))
    obsid, snrg = int(donor.header["OBSID"]), snrg_value(donor.header)
    rng = np.random.default_rng([SEED, obsid])
    profiles = injection_profiles(source_grid) if historical else off_grid_profiles(source_grid)
    for (subset, teff, logg, rotation, boundary), profile in profiles:
        signal = np.interp(rest_wave, source_grid.wave, profile)
        for repeat in range(replicates):
            flux = signal + rng.normal(size=len(signal)) * sigma
            record = dict(subset=subset, true_teff_K=teff, true_logg=logg, vsini_kms=rotation,
                          node_boundary=boundary, donor_obsid=obsid, snrg=snrg, noise_draw=repeat + 1)
            yield record, flux, ivar


def trial_chi2_policy(model, paths, grid, before):
    """Replay the withdrawn check only for the paired experiment."""
    after = before.copy()
    for index, (path, (_, status)) in enumerate(zip(paths, before, strict=True)):
        if status != "AstroSLAM":
            continue
        flux, weight = normalize_spectrum(SpectrumReader.read(path), model.wave)
        try:
            physical = grid.fit(model.wave, flux, weight)
        except ValueError as error:
            after[index] = (None, f"AstroSLAM physical fit unavailable: {error}")
            continue
        if not np.isfinite(physical.reduced_chi2):
            after[index] = (None, "physical fit reduced chi2 is nonfinite")
        elif physical.reduced_chi2 > grid.max_reduced_chi2:
            after[index] = (None, "physical fit residuals exceed the development-sample limit")
    return after


def run_injections(model, locked_grid, source_grid, donor, replicates, *, historical):
    records, paths = [], []
    with TemporaryDirectory(prefix="gravity-injections-") as temporary:
        for record, flux, ivar in injected_spectra(source_grid, donor, replicates, historical=historical):
            data = np.stack((flux, ivar, donor.wavelength, donor.and_mask, donor.or_mask))
            path = Path(temporary) / f"injection-{len(paths):04d}.fits"
            fits.PrimaryHDU(data, header=donor.header).writeto(path)
            paths.append(path)
            records.append(record)
        with (Path(temporary) / "slam.log").open("w") as log, redirect_stdout(log):
            before = historical_route(model, paths, locked_grid, match_templates=False)
            policies = {"before": before}
            if not historical:
                policies["after"] = trial_chi2_policy(model, paths, locked_grid, before)
    return pd.concat([trial_results(records, outcomes).assign(policy=policy)
                      for policy, outcomes in policies.items()], ignore_index=True)


def trial_results(records, outcomes):
    rows = []
    for record, (labels, status) in zip(records, outcomes, strict=True):
        flagged = labels is None
        error = np.nan if flagged else labels[1] - record["true_logg"]
        accurate = not flagged and abs(error) <= TOLERANCE_DEX + 1e-12
        rows.append(dict(record, estimated_teff_K=np.nan if flagged else labels[0],
                         estimated_logg=np.nan if flagged else labels[1], status=status, delta_logg=error,
                         flagged=flagged, within_tolerance=accurate, false_pass=not flagged and not accurate))
    return pd.DataFrame(rows)


def summarize(results):
    group_columns = ["synthetic_grid", "subset", "noise_profile"]
    if "policy" in results:
        group_columns.append("policy")
    combined = pd.concat([results, results.assign(noise_profile="all")])
    summary = combined.groupby(group_columns, sort=False, as_index=False).agg(
        trials=("flagged", "size"), flagged=("flagged", "sum"),
        recovered=("within_tolerance", "sum"), false_passes=("false_pass", "sum"),
    )
    summary["returned"] = summary.trials - summary.flagged
    summary["coverage"] = summary.returned / summary.trials
    summary["recovery_rate"] = summary.recovered / summary.trials
    summary["false_pass_rate"] = summary.false_passes / summary.trials
    summary["false_pass_rate_given_return"] = summary.false_passes / summary.returned
    return summary


def on_grid_rejections(baseline):
    grid_trials = pd.read_csv(baseline).query("subset == 'grid'")
    if grid_trials.empty or grid_trials.status.eq("AstroSLAM").any():
        raise ValueError("Expected historical on-grid trials with no AstroSLAM returns.")
    return (grid_trials[grid_trials.flagged].groupby(["status", "synthetic_grid"]).size()
            .unstack(fill_value=0).rename_axis("flag").reset_index())


def run_batch(task):
    label, level, obsid, grid_path, source_path, model_path, cache, historical = task
    locked_grid = OpticalGrid.load(grid_path)
    source_grid = locked_grid if source_path == grid_path else OpticalGrid.load(source_path)
    donor = SpectrumReader.read(cache / f"lamost-{obsid}.fits")
    print(f"Injecting {label}, {level} S/N ({snrg_value(donor.header):.2f})", flush=True)
    results = run_injections(Slam.load_dump(model_path), locked_grid, source_grid, donor,
                             replicates=2, historical=historical)
    print(f"Finished {label}, {level} S/N", flush=True)
    return results.assign(synthetic_grid=label, noise_profile=level)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True, help="Locked R=1800 release grid.")
    parser.add_argument("--alternate-grid", type=Path, required=True, help="R=1800 grid synthesized with gfATO.")
    parser.add_argument("--model", type=Path, default=PROJECT_ROOT / "ob_star_slam.joblib")
    parser.add_argument("--cache", type=Path, default=PROJECT_ROOT / "data" / "LAMOST_cache")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "validation")
    parser.add_argument("--historical", action="store_true", help="Reproduce the original on-grid and analog baseline.")
    parser.add_argument("--on-grid-baseline", type=Path,
                        default=PROJECT_ROOT / "validation" / "gravity_injection_per_trial.csv")
    parser.add_argument("--jobs", type=int, default=1, help="Number of independent injection batches to run in parallel.")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least one.")
    locked_grid = OpticalGrid.load(args.grid)
    if locked_grid.low_gravity_screen is None or locked_grid.max_reduced_chi2 is None:
        parser.error("--grid must contain the locked screen and fit-quality ceiling.")
    if not args.historical:
        rejections = on_grid_rejections(args.on_grid_baseline)
        rejections.to_csv(args.output / "gravity_on_grid_rejections.csv", index=False)
        print(rejections.to_string(index=False), flush=True)
    sources = (("gfTLUSTYALL", args.grid), ("gfATO", args.alternate_grid))
    tasks = [(label, level, obsid, args.grid, source, args.model, args.cache, args.historical)
             for label, source in sources for level, obsid in NOISE_DONORS.items()]
    if args.jobs == 1:
        measurements = list(map(run_batch, tasks))
    else:
        with ProcessPoolExecutor(max_workers=min(args.jobs, len(tasks))) as executor:
            measurements = list(executor.map(run_batch, tasks))
    results = pd.concat(measurements, ignore_index=True)
    prefix = "gravity_injection" if args.historical else "gravity_off_grid"
    if args.historical:
        results = results.drop(columns="policy")
    summary = summarize(results)
    results.to_csv(args.output / f"{prefix}_per_trial.csv", index=False)
    summary.to_csv(args.output / f"{prefix}_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
