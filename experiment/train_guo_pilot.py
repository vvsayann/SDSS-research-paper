"""Compare two Guo-only pilot fits on the frozen ten-star catalog benchmark."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from followup_validation import benchmark_regions, estimate, load_spectrum, sky
from prepare_ob_sample import guo_labels
from slam.slam import Slam
from spectral_domain import MIN_LOGG, TEMPERATURE_GAP_K
from train_b_stars import LABELS, PROJECT_ROOT, read_spectra


VALIDATION = PROJECT_ROOT / "validation"


def pilot_sample(catalog_path, guo_path, training_ids_path, flags_path):
    catalog = pd.read_csv(catalog_path, dtype={"gaia_source_id": str})
    trained = pd.read_csv(training_ids_path).obsid
    flags = pd.read_csv(flags_path).obsid
    rows = catalog[catalog.obsid.isin(trained) & ~catalog.obsid.isin(flags)].copy()
    reference = pd.DataFrame(guo_labels(guo_path).values()).rename(
        columns={"ObsID": "obsid", "Teff": "teff_K", "log(g)": "logg",
                 "RAJ2000": "guo_ra", "DEJ2000": "guo_dec"}
    )
    columns = ["obsid", *LABELS, "guo_ra", "guo_dec"]
    rows = rows.drop(columns=LABELS).merge(
        reference[columns].astype({"obsid": int, "teff_K": float, "logg": float}),
        on="obsid", validate="one_to_one",
    )
    sep = sky(rows.ra_deg, rows.dec_deg).separation(sky(rows.guo_ra, rows.guo_dec))
    if (sep.arcsec >= 2).any() or rows.star_id.duplicated().any():
        raise ValueError("Pilot labels disagree with the input spectrum identities.")
    lo, hi = TEMPERATURE_GAP_K
    rows["in_temperature_gap"] = rows.teff_K.between(lo, hi, inclusive="neither")
    rows["below_logg_floor"] = rows.logg < MIN_LOGG
    return rows


def train_and_compare(name, wave, train, flux, ivar, benchmark, observed):
    print(f"Fitting {name} with {len(train)} real spectra.", flush=True)
    model = Slam(wave, flux, ivar, train[LABELS].to_numpy())
    model.train_pixels(method="simple", C=2.0, epsilon=0.1, gamma=1.0, cv=1, n_jobs=1, verbose=0)
    predicted, reliable = estimate(model, observed)
    if not np.isfinite(predicted).all():
        raise ValueError(f"Nonfinite estimates in pilot {name}.")
    values = benchmark.copy()
    values[["raw_teff_K", "raw_logg"]] = predicted
    values["reliable"] = reliable
    for label in LABELS:
        values[f"delta_{label}"] = values[f"raw_{label}"] - values[label]
    return model, values.assign(model=name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Directory with frozen benchmark FITS.")
    parser.add_argument("--training-dir", type=Path, default=PROJECT_ROOT / "data" / "OB_Spectra")
    parser.add_argument("--guo", type=Path, default=PROJECT_ROOT / "data" / "guo_inrange.tsv")
    parser.add_argument("--output", type=Path, default=VALIDATION)
    args = parser.parse_args()
    model_path = args.output / "ob_guo_pilot.joblib"
    if model_path.exists():
        raise FileExistsError(f"Choose a new output directory. {model_path} exists.")

    rows = pilot_sample(args.training_dir / "fits_parameters_only.csv", args.guo,
                        VALIDATION / "training_quality.csv", VALIDATION / "flagged_spectra.csv")
    bench = pd.read_csv(VALIDATION / "reference_stars.csv", dtype={"gaia_source_id": str})
    _, sep, _ = sky(bench.ra_deg, bench.dec_deg).match_to_catalog_sky(sky(rows.ra_deg, rows.dec_deg))
    if (bench.obsid.isin(rows.obsid).any() or (sep.arcsec <= 2).any()
            or bench.gaia_source_id.isin(rows.gaia_source_id.dropna()).any()):
        raise ValueError("Pilot training overlaps the frozen ten-star benchmark.")
    observed = [load_spectrum(row, args.cache, False) for _, row in bench.iterrows()]
    wave = np.arange(3900.0, 6801.0, 2.0)
    flux, ivar = read_spectra((args.training_dir / name for name in rows.filename), wave)
    use_core = ~(rows.in_temperature_gap | rows.below_logg_floor)
    _, core_results = train_and_compare(
        "Guo core", wave, rows[use_core], flux[use_core], ivar[use_core], bench, observed
    )
    augmented, augmented_results = train_and_compare(
        "Guo coverage pilot", wave, rows, flux, ivar, bench, observed
    )

    # Use the same reference-defined regions for both pilots and the archived baseline.
    baseline = Slam.load_dump(PROJECT_ROOT / "ob_star_slam.joblib")
    baseline_results = pd.read_csv(VALIDATION / "benchmark_results.csv",
                                   dtype={"gaia_source_id": str}).rename(columns={
        "estimated_teff_K": "raw_teff_K", "estimated_logg": "raw_logg",
    })
    _, reliable = estimate(baseline, observed)
    baseline_results = baseline_results.assign(reliable=reliable, model="Original mixed fit")
    results = pd.concat([baseline_results[core_results.columns], core_results, augmented_results],
                        ignore_index=True)
    summary = pd.concat(
        [benchmark_regions(group, baseline).assign(model=name)
         for name, group in results.groupby("model", sort=False)], ignore_index=True
    )
    args.output.mkdir(parents=True, exist_ok=True)
    rows[["obsid", "filename", "star_id", "gaia_source_id", "spectral_group", *LABELS,
          "in_temperature_gap", "below_logg_floor"]].to_csv(args.output / "guo_pilot_training.csv", index=False)
    results.to_csv(args.output / "guo_pilot_benchmark.csv", index=False, float_format="%.6f")
    summary.to_csv(args.output / "guo_pilot_regions.csv", index=False, float_format="%.6f")
    augmented.save_dump(model_path, overwrite=False, compress=3)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
