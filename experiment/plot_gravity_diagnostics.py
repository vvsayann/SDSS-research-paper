"""Plot the frozen physical-fit and independent HotPayne gravity residuals."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


VALIDATION = Path(__file__).with_name("validation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rotation", type=Path, default=VALIDATION / "gravity_literature_rotation.csv")
    parser.add_argument("--output", type=Path, default=VALIDATION / "gravity_residual_diagnostics.png")
    args = parser.parse_args()

    labels = pd.read_csv(VALIDATION / "label_calibration_independent.csv")
    rotation = pd.read_csv(args.rotation, dtype={"star": str}).set_index("star")
    visits = pd.read_csv(VALIDATION / "benchmark_results.csv", usecols=["obsid", "snrg"])
    frozen = pd.read_csv(VALIDATION / "tlusty_native_benchmark.csv").query("reference_logg < 3.25")
    frozen = frozen.merge(visits, on="obsid")

    series = []
    for name, rows, columns in (
        ("HotPayne raw", labels, ("reference_id", "independent_teff_K", "independent_logg", "raw_logg")),
        ("HotPayne corrected", labels, ("reference_id", "independent_teff_K", "independent_logg", "corrected_logg")),
        ("Frozen AstroSLAM", frozen, ("obsid", "reference_teff_K", "reference_logg", "astroslam_logg")),
        ("Frozen TLUSTY grid", frozen, ("obsid", "reference_teff_K", "reference_logg", "logg")),
    ):
        points = rows[[*columns, "snrg"]].copy()
        points.columns = ["star", "teff_K", "reference_logg", "estimated_logg", "snrg"]
        points = points.join(rotation, on=points.star.astype(str))
        points["delta_logg"] = points.estimated_logg - points.reference_logg
        points["series"] = name
        series.append(points)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), sharey=True, layout="constrained")
    axes[0].set_ylabel("Estimated − published log g (dex)")
    for ax, key, label in zip(axes, ("teff_K", "snrg", "vsini_kms"),
                              ("Published effective temperature (kK)", "LAMOST g-band S/N", "Published v sin i (km/s)")):
        ax.axhspan(-0.30, 0.30, color="#e5eee9")
        ax.axhline(0, linewidth=0.8, color="#747e79")
        for points, color, marker in zip(series, ("#557c9d", "#153859", "#bc702c", "#8a321e"), ("o", "o", "^", "^")):
            x = points[key] / 1000 if key == "teff_K" else points[key]
            y = points.delta_logg
            ax.scatter(x, y, color=color, marker=marker, s=39, label=points.series.iloc[0], alpha=0.86)
            valid = np.isfinite(x) & np.isfinite(y)
            if valid.sum() >= 3 and x[valid].nunique() > 1:
                rho = spearmanr(x[valid], y[valid]).statistic
                print(f"{points.series.iloc[0]}, {key}: rho={rho:+.2f}, n={valid.sum()}")
        ax.set_xlabel(label)
        ax.spines[["top", "right"]].set_visible(False)

    axes[0].legend(loc="lower left", fontsize=8, frameon=False)
    fig.suptitle("Gravity residuals in the LAMOST comparison samples", fontsize=15, weight="bold")
    fig.savefig(args.output, dpi=200)
    pd.concat(series, ignore_index=True).to_csv(args.output.with_suffix(".csv"), index=False)


if __name__ == "__main__":
    main()
