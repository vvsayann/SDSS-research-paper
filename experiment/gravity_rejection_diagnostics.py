"""Diagnose saved injection outcomes using the original noise draws and locked fitter."""

import argparse
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

from gravity_injection_recovery import injected_spectra, NOISE_DONORS
from gravity_ablation import TOLERANCE_DEX
from slam.slam import Slam
from spectral_domain import MIN_LOGG
from spectrum_reader import SpectrumReader
from tlusty_grid import OpticalGrid
from train_b_stars import PROJECT_ROOT, normalize_spectrum


OUTPUT = PROJECT_ROOT / "validation"
DISAGREEMENT = "low-gravity line profiles disagree with the physical fit"


def plot_training(model):
    catalog = pd.read_csv(PROJECT_ROOT / "data/OB_Spectra/fits_parameters_only.csv")
    holdout = pd.read_csv(PROJECT_ROOT / "ob_star_slam.holdout.csv")
    stars = catalog[~catalog.star_id.isin(holdout.star_id)].copy()
    if stars.star_id.duplicated().any() or not np.allclose(stars[["teff_K", "logg"]], model.tr_labels):
        raise ValueError("Catalog identifiers and model training labels must align.")
    stars[["teff_K", "logg"]] = model.tr_labels
    low = stars.logg <= MIN_LOGG
    fig, ax = plt.subplots(figsize=(9, 5.4), layout="constrained")
    ax.set_title("AstroSLAM training stars", loc="left", fontsize=18, weight="bold", pad=12)
    ax.axhspan(3.0, MIN_LOGG, color="#fff1ce")
    ax.axhline(MIN_LOGG, color="#926114", linestyle="--", linewidth=1.3)
    for group, color, marker in (("B", "#12609a", "o"), ("O", "#bb4252", "^")):
        rows = stars[stars.spectral_group == group]
        ax.scatter(rows.teff_K, rows.logg, color=color, marker=marker, s=43,
                   edgecolor="white", linewidth=0.5, label=f"{group} stars ({len(rows)})")
    ax.text(0.98, 3.08, f"{low.sum()} of {len(stars)} stars at log g ≤ {MIN_LOGG}",
            transform=ax.get_yaxis_transform(), ha="right", color="#774500", weight="bold")
    ax.set(ylim=(3, 4.8), xlabel="Effective temperature (K)", ylabel="log g (cgs)")
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.spines[["right", "top"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e0e5ea")
    ax.legend(loc="upper left", frameon=False, ncols=2)
    fig.savefig(OUTPUT / "astroslam_training_gravity.png", dpi=180)
    plt.close(fig)


def replay_disagreements(model, locked, sources, trials):
    rows = []
    for label, source in sources.items():
        for level, obsid in NOISE_DONORS.items():
            donor = SpectrumReader.read(PROJECT_ROOT / f"data/LAMOST_cache/lamost-{obsid}.fits")
            saved = trials[(trials.synthetic_grid == label) & (trials.noise_profile == level)]
            draws = injected_spectra(source, donor, 2, historical=True)
            for (truth, flux, ivar), row in zip(draws, saved.itertuples(), strict=True):
                if any(value != getattr(row, key) for key, value in truth.items() if value is not None):
                    raise ValueError("Injection order or input labels differ from the saved trials.")
                if row.subset != "grid" or row.status != DISAGREEMENT:
                    continue
                spectrum = replace(donor, flux=flux, inverse_variance=ivar)
                normalized, weight = normalize_spectrum(spectrum, model.wave)
                fit = locked.fit(model.wave, normalized, weight)
                if fit.at_boundary or fit.logg < MIN_LOGG:
                    raise ValueError("Physical replay contradicts saved rejection.")
                error = fit.logg - row.true_logg
                rows.append(dict(truth, synthetic_grid=label, noise_profile=level, physical_logg=fit.logg,
                                 delta_logg=error, within_tolerance=abs(error) <= TOLERANCE_DEX + 1e-12))
            print(f"Replayed {label}, {level} S/N", flush=True)
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--alternate-grid", type=Path, required=True)
    args = parser.parse_args()
    model = Slam.load_dump(PROJECT_ROOT / "ob_star_slam.joblib")
    plot_training(model)
    locked = OpticalGrid.load(args.grid)
    sources = {"gfTLUSTYALL": locked, "gfATO": OpticalGrid.load(args.alternate_grid)}
    trials = pd.read_csv(OUTPUT / "gravity_injection_per_trial.csv")
    boundary = trials[(trials.subset == "grid") & trials.status.eq("best physical fit lies on the grid boundary")]
    print(boundary.groupby(["synthetic_grid", "node_boundary"]).size())
    off = pd.read_csv(OUTPUT / "gravity_off_grid_per_trial.csv")
    returned = off[(off.policy == "before") & ~off.flagged].copy()
    returned["estimator"] = returned.status.str.split().str[0]
    print(returned.groupby(["synthetic_grid", "estimator"]).false_pass.agg(["sum", "size"]))
    errors = replay_disagreements(model, locked, sources, trials)
    errors.to_csv(OUTPUT / "gravity_screen_disagreement_errors.csv", index=False)
    print(errors.groupby("synthetic_grid").delta_logg.describe().to_string())
    print(errors.groupby("synthetic_grid").within_tolerance.sum())


if __name__ == "__main__":
    main()
