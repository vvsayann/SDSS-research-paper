"""Generate §6-compliant BOSSNet figure triples (CSV + PNG + PDF) and Markdown summary."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
STYLE_DIR = REPO_ROOT / "Mohsin_Tahir" / "experiments" / "SpectralClassifier" / "scripts"
sys.path.insert(0, str(STYLE_DIR))

import plot_style as ps  # noqa: E402

BOSSNET_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BOSSNET_DIR / "results"
SDSS_PREDS_CSV = RESULTS_DIR / "bossnet_sdss_predictions.csv"
LAMOST_PREDS_CSV = RESULTS_DIR / "bossnet_lamost_predictions.csv"
SN_VALUES_CSV = REPO_ROOT / "Spectrum" / "sn_values.csv"
RF_LAMOST_CSV = (
    REPO_ROOT
    / "Mohsin_Tahir"
    / "experiments"
    / "SpectralClassifier"
    / "results"
    / "lamost_stars"
    / "Classification_Results_RF.csv"
)

REQUIRED_PRED_COLS = [
    "id",
    "logg",
    "logTeff",
    "FeH",
    "rv",
    "logg_median",
    "logTeff_median",
    "FeH_median",
    "rv_median",
    "logg_std",
    "logTeff_std",
    "FeH_std",
    "rv_std",
]
OB_TEFF_CUTOFF_K = 30000.0


def load_and_validate_predictions(path: Path, expected_rows: int) -> pd.DataFrame:
    """Load BOSSNet prediction CSV and fail loudly on missing columns, row count, or NaNs."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing prediction CSV: {path}")
    df = pd.read_csv(path)
    missing = [col for col in REQUIRED_PRED_COLS if col not in df.columns]
    if missing:
        raise ValueError(f"{path} missing columns: {missing}")
    if len(df) != expected_rows:
        raise ValueError(f"{path} expected {expected_rows} rows, got {len(df)}")
    if df[REQUIRED_PRED_COLS].isna().any().any():
        raise ValueError(f"{path} contains NaN values in prediction columns")

    out = df.copy()
    out["filename"] = out["id"].map(os.path.basename)
    out["star_id"] = out["filename"].str.replace(".fits", "", regex=False)
    out["Teff_K"] = 10.0 ** out["logTeff"]
    out["Teff_median_K"] = 10.0 ** out["logTeff_median"]
    out["Teff_std_K"] = out["Teff_K"] * np.log(10.0) * out["logTeff_std"]
    out["Teff_rel_err_pct"] = 100.0 * out["Teff_std_K"] / out["Teff_K"]
    return out


def save_figure_pair(fig: plt.Figure, stem: Path) -> None:
    """Save synchronized raster PNG and vector PDF outputs using shared style constants."""
    for fmt in (ps.RASTER_FORMAT, ps.VECTOR_FORMAT):
        kwargs = {"dpi": ps.RASTER_DPI} if fmt == ps.RASTER_FORMAT else {}
        fig.savefig(stem.with_suffix(f".{fmt}"), format=fmt, **kwargs)
    plt.close(fig)


def add_footer(fig: plt.Figure, text: str) -> None:
    """Add bottom provenance footer consistent with SpectralClassifier figures."""
    fig.text(
        0.5,
        ps.FOOTER_Y,
        text,
        ha="center",
        va="bottom",
        fontsize=ps.FONT_SIZES["footer"],
        color=ps.TEXT_DARK,
    )


def style_kiel_axes(ax: plt.Axes, title: str) -> None:
    """Apply standard Kiel-diagram axis formatting with inverted Teff and log g."""
    ax.invert_xaxis()
    ax.invert_yaxis()
    ax.axvline(
        OB_TEFF_CUTOFF_K,
        color=ps.HIGHLIGHT_EDGE_COLOR,
        linestyle="--",
        linewidth=ps.THRESHOLD_LINEWIDTH,
        label=f"O/B ref ({OB_TEFF_CUTOFF_K:,.0f} K)",
    )
    ax.set_xlabel(r"$T_{\mathrm{eff}}$ (K)", fontsize=ps.FONT_SIZES["axis_label"])
    ax.set_ylabel(r"$\log g$ (dex)", fontsize=ps.FONT_SIZES["axis_label"])
    ax.set_title(title, fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax.grid(alpha=ps.GRID_ALPHA, linestyle=":")


def make_sdss_figure(sdss_df: pd.DataFrame) -> None:
    """Generate the SDSS 60-spectrum BOSSNet summary CSV, PNG, and PDF."""
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    fig.subplots_adjust(left=0.07, right=0.96, top=0.90, bottom=0.09, wspace=0.28, hspace=0.30)
    fig.suptitle(
        f"BOSSNet Stellar Parameter Predictions — SDSS Optical Spectra (N = {len(sdss_df)}, u = 20 MC Draws)",
        fontsize=ps.FONT_SIZES["suptitle"],
        fontweight="bold",
        color=ps.TEXT_DARK,
    )

    ax_kiel, ax_hist = axes[0]
    ax_feh_rv, ax_sn = axes[1]

    # Top-left: Kiel diagram colored by S/N
    ax_kiel.errorbar(
        sdss_df["Teff_K"],
        sdss_df["logg"],
        xerr=sdss_df["Teff_std_K"],
        yerr=sdss_df["logg_std"],
        fmt="none",
        ecolor=ps.BOX_EDGE_COLOR,
        elinewidth=0.9,
        alpha=0.8,
        zorder=1,
    )
    sc1 = ax_kiel.scatter(
        sdss_df["Teff_K"],
        sdss_df["logg"],
        c=sdss_df["sn_median_all"],
        cmap=ps.HEATMAP_CMAP,
        edgecolors=ps.TEXT_DARK,
        linewidths=0.6,
        s=55,
        zorder=2,
    )
    style_kiel_axes(ax_kiel, "Kiel Diagram (Teff vs log g, colored by S/N)")
    ax_kiel.legend(loc="lower left", fontsize=ps.FONT_SIZES["legend"])
    cbar1 = fig.colorbar(sc1, ax=ax_kiel, pad=0.02)
    cbar1.set_label("sn_median_all", fontsize=ps.FONT_SIZES["axis_label"])

    # Top-right: Teff histogram
    q25, med_teff, q75 = np.quantile(sdss_df["Teff_K"], [0.25, 0.50, 0.75])
    ax_hist.hist(
        sdss_df["Teff_K"],
        bins=14,
        color=ps.O_COLOR,
        alpha=ps.BAR_ALPHA,
        edgecolor=ps.TEXT_DARK,
    )
    ax_hist.axvline(med_teff, color=ps.HIGHLIGHT_EDGE_COLOR, linestyle="--", linewidth=1.6, label=f"Median: {med_teff:,.0f} K")
    ax_hist.axvspan(q25, q75, color=ps.B_COLOR, alpha=0.16, label=f"IQR: {q25:,.0f}–{q75:,.0f} K")
    ax_hist.set_xlabel(r"Predicted $T_{\mathrm{eff}}$ (K)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_hist.set_ylabel("Number of Spectra", fontsize=ps.FONT_SIZES["axis_label"])
    ax_hist.set_title("Effective Temperature Distribution", fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax_hist.grid(alpha=ps.GRID_ALPHA, linestyle=":")
    ax_hist.legend(loc="upper right", fontsize=ps.FONT_SIZES["legend"])

    # Bottom-left: [Fe/H] vs RV colored by Teff
    sc2 = ax_feh_rv.scatter(
        sdss_df["rv"],
        sdss_df["FeH"],
        c=sdss_df["Teff_K"],
        cmap="plasma",
        edgecolors=ps.TEXT_DARK,
        linewidths=0.6,
        s=55,
    )
    ax_feh_rv.set_xlabel("Radial Velocity RV (km/s)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_feh_rv.set_ylabel("[Fe/H] (dex)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_feh_rv.set_title("Metallicity vs Radial Velocity", fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax_feh_rv.grid(alpha=ps.GRID_ALPHA, linestyle=":")
    cbar2 = fig.colorbar(sc2, ax=ax_feh_rv, pad=0.02)
    cbar2.set_label(r"$T_{\mathrm{eff}}$ (K)", fontsize=ps.FONT_SIZES["axis_label"])

    # Bottom-right: S/N vs Relative Teff Uncertainty (%)
    corr_teff = sdss_df["sn_median_all"].corr(sdss_df["logTeff_std"])
    corr_logg = sdss_df["sn_median_all"].corr(sdss_df["logg_std"])
    ax_sn.scatter(
        sdss_df["sn_median_all"],
        sdss_df["Teff_rel_err_pct"],
        color=ps.B_COLOR,
        alpha=ps.BAR_ALPHA,
        edgecolors=ps.TEXT_DARK,
        linewidths=0.6,
        s=55,
    )
    ax_sn.set_xlabel("Spectrum Median S/N (sn_median_all)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_sn.set_ylabel(r"Relative $T_{\mathrm{eff}}$ Uncertainty (%)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_sn.set_title("S/N vs Prediction Uncertainty", fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax_sn.grid(alpha=ps.GRID_ALPHA, linestyle=":")

    summary_txt = (
        f"N = {len(sdss_df)} (all SDSS subclass = OB)\n"
        f"Teff: {sdss_df['Teff_K'].min():,.0f}–{sdss_df['Teff_K'].max():,.0f} K (med {med_teff:,.0f} K)\n"
        f"log g: {sdss_df['logg'].min():.2f}–{sdss_df['logg'].max():.2f} (med {sdss_df['logg'].median():.2f})\n"
        f"[Fe/H]: {sdss_df['FeH'].min():.2f}–{sdss_df['FeH'].max():.2f} (med {sdss_df['FeH'].median():.2f})\n"
        f"corr(S/N, logTeff_std) = {corr_teff:+.3f}\n"
        f"corr(S/N, logg_std) = {corr_logg:+.3f}"
    )
    ax_sn.text(
        0.97,
        0.95,
        summary_txt,
        transform=ax_sn.transAxes,
        ha="right",
        va="top",
        fontsize=ps.FONT_SIZES["summary_box"],
        bbox={"boxstyle": "round,pad=0.4", "facecolor": ps.BOX_FACE_COLOR, "edgecolor": ps.BOX_EDGE_COLOR},
    )

    add_footer(
        fig,
        "Source: Mohsin_Tahir/experiments/BOSSNet/results/bossnet_sdss_predictions.csv + Spectrum/sn_values.csv | "
        "Generated by plot_bossnet_results.py",
    )

    stem = RESULTS_DIR / "bossnet_sdss_summary"
    sdss_df.to_csv(stem.with_suffix(".csv"), index=False)
    save_figure_pair(fig, stem)


def make_lamost_figure(lam_df: pd.DataFrame) -> None:
    """Generate the LAMOST BOSSNet vs SpectralClassifier RF comparison CSV, PNG, and PDF."""
    matched = lam_df[lam_df["RF_Class"].isin(["O", "B"])].copy()
    matched_sorted = matched.sort_values("Teff_K", ascending=True).reset_index(drop=True)
    dup_rows = lam_df[lam_df["RF_Class"].isna()]

    fig, axes = plt.subplots(2, 2, figsize=(16, 11))
    fig.subplots_adjust(left=0.14, right=0.96, top=0.90, bottom=0.08, wspace=0.26, hspace=0.30)
    fig.suptitle(
        f"BOSSNet vs SpectralClassifier (RF) — LAMOST DR8 Spectra (N = {len(matched)} matched + {len(dup_rows)} duplicate)",
        fontsize=ps.FONT_SIZES["suptitle_comparison"],
        fontweight="bold",
        color=ps.TEXT_DARK,
    )

    ax_bar, ax_kiel = axes[0]
    ax_prob, ax_feh_rv = axes[1]

    # Top-left: Horizontal Teff bar chart sorted by Teff
    colors = [ps.O_COLOR if c == "O" else ps.B_COLOR for c in matched_sorted["RF_Class"]]
    y_pos = np.arange(len(matched_sorted))
    ax_bar.barh(
        y_pos,
        matched_sorted["Teff_K"],
        xerr=matched_sorted["Teff_std_K"],
        color=colors,
        alpha=ps.BAR_ALPHA,
        edgecolor=ps.TEXT_DARK,
        linewidth=0.5,
        ecolor=ps.TEXT_DARK,
        capsize=2.5,
    )
    ax_bar.axvline(
        OB_TEFF_CUTOFF_K,
        color=ps.HIGHLIGHT_EDGE_COLOR,
        linestyle="--",
        linewidth=ps.THRESHOLD_COMP_LINEWIDTH,
        label=f"{OB_TEFF_CUTOFF_K:,.0f} K O/B ref",
    )
    labels = [f"{sid} ({st})" for sid, st in zip(matched_sorted["star_id"], matched_sorted["RF_ST"])]
    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(labels, fontsize=ps.FONT_SIZES["tick_star_comp"])
    ax_bar.set_xlabel(r"BOSSNet Predicted $T_{\mathrm{eff}} \pm \sigma$ (K)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_bar.set_title("Per-Star Teff Ranked by BOSSNet (with RF Subtype)", fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax_bar.grid(axis="x", alpha=ps.GRID_ALPHA, linestyle=":")
    ax_bar.legend(loc="lower right", fontsize=ps.FONT_SIZES["legend"])

    # Top-right: Kiel diagram grouped by RF O vs B
    for cls, color, label in [("O", ps.O_COLOR, "RF O-type (n=15)"), ("B", ps.B_COLOR, "RF B-type (n=4)")]:
        sub = matched[matched["RF_Class"] == cls]
        ax_kiel.errorbar(
            sub["Teff_K"],
            sub["logg"],
            xerr=sub["Teff_std_K"],
            yerr=sub["logg_std"],
            fmt="none",
            ecolor=ps.BOX_EDGE_COLOR,
            elinewidth=1.0,
            zorder=1,
        )
        ax_kiel.scatter(
            sub["Teff_K"],
            sub["logg"],
            color=color,
            edgecolors=ps.TEXT_DARK,
            linewidths=0.7,
            s=70,
            label=label,
            zorder=2,
        )
    for _, row in matched[matched["RF_Class"] == "B"].iterrows():
        ax_kiel.annotate(
            f"{row['RF_ST']}",
            (row["Teff_K"], row["logg"]),
            textcoords="offset points",
            xytext=(6, 5),
            fontsize=ps.FONT_SIZES["bar_label"],
            color=ps.TEXT_DARK,
        )
    style_kiel_axes(ax_kiel, "LAMOST Kiel Diagram by RF Class")
    ax_kiel.legend(loc="lower left", fontsize=ps.FONT_SIZES["legend"])

    # Bottom-left: RF Total_O_Prob vs BOSSNet Teff
    for cls, color, label in [("O", ps.O_COLOR, "RF O-type"), ("B", ps.B_COLOR, "RF B-type")]:
        sub = matched[matched["RF_Class"] == cls]
        ax_prob.errorbar(
            sub["Total_O_Prob"],
            sub["Teff_K"],
            yerr=sub["Teff_std_K"],
            fmt="o",
            color=color,
            markeredgecolor=ps.TEXT_DARK,
            ecolor=ps.BOX_EDGE_COLOR,
            markersize=7,
            label=label,
        )
    ax_prob.axvline(
        ps.OB_PROB_THRESHOLD,
        color=ps.TEXT_DARK,
        linestyle=":",
        linewidth=ps.THRESHOLD_COMP_LINEWIDTH,
        label=f"RF O/B threshold ({ps.OB_PROB_THRESHOLD:.2f})",
    )
    ax_prob.axhline(
        OB_TEFF_CUTOFF_K,
        color=ps.HIGHLIGHT_EDGE_COLOR,
        linestyle="--",
        linewidth=ps.THRESHOLD_COMP_LINEWIDTH,
        label=f"{OB_TEFF_CUTOFF_K:,.0f} K O/B ref",
    )
    ax_prob.set_xlabel("SpectralClassifier RF Total_O_Prob", fontsize=ps.FONT_SIZES["axis_label"])
    ax_prob.set_ylabel(r"BOSSNet Predicted $T_{\mathrm{eff}}$ (K)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_prob.set_title("RF O-Type Probability vs BOSSNet Teff", fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax_prob.grid(alpha=ps.GRID_ALPHA, linestyle=":")
    ax_prob.legend(loc="upper left", fontsize=ps.FONT_SIZES["legend"])

    # Bottom-right: [Fe/H] vs RV + summary box
    for cls, color, label in [("O", ps.O_COLOR, "RF O-type"), ("B", ps.B_COLOR, "RF B-type")]:
        sub = matched[matched["RF_Class"] == cls]
        ax_feh_rv.scatter(
            sub["rv"],
            sub["FeH"],
            color=color,
            edgecolors=ps.TEXT_DARK,
            linewidths=0.7,
            s=70,
            label=label,
        )
    ax_feh_rv.set_xlabel("Radial Velocity RV (km/s)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_feh_rv.set_ylabel("[Fe/H] (dex)", fontsize=ps.FONT_SIZES["axis_label"])
    ax_feh_rv.set_title("Metallicity vs Radial Velocity", fontsize=ps.FONT_SIZES["panel_title"], fontweight="bold")
    ax_feh_rv.grid(alpha=ps.GRID_ALPHA, linestyle=":")
    ax_feh_rv.legend(loc="lower left", fontsize=ps.FONT_SIZES["legend"])

    o_sub = matched[matched["RF_Class"] == "O"]
    b_sub = matched[matched["RF_Class"] == "B"]
    summary_txt = (
        f"RF O-type (n={len(o_sub)}): Teff {o_sub['Teff_K'].min():,.0f}–{o_sub['Teff_K'].max():,.0f} K "
        f"(med {o_sub['Teff_K'].median():,.0f} K)\n"
        f"RF B-type (n={len(b_sub)}): Teff {b_sub['Teff_K'].min():,.0f}–{b_sub['Teff_K'].max():,.0f} K "
        f"(med {b_sub['Teff_K'].median():,.0f} K)\n"
        f"Note: spec-58080-GAC092N46M1_sp03-022 matches lamost_604403022"
    )
    ax_feh_rv.text(
        0.97,
        0.04,
        summary_txt,
        transform=ax_feh_rv.transAxes,
        ha="right",
        va="bottom",
        fontsize=ps.FONT_SIZES["summary_box"],
        bbox={"boxstyle": "round,pad=0.4", "facecolor": ps.BOX_FACE_COLOR, "edgecolor": ps.BOX_EDGE_COLOR},
    )

    add_footer(
        fig,
        "Source: Mohsin_Tahir/experiments/BOSSNet/results/bossnet_lamost_predictions.csv + "
        "Classification_Results_RF.csv | Generated by plot_bossnet_results.py",
    )

    stem = RESULTS_DIR / "bossnet_lamost_comparison"
    lam_df.to_csv(stem.with_suffix(".csv"), index=False)
    save_figure_pair(fig, stem)


def format_markdown_summary(sdss_df: pd.DataFrame, lam_df: pd.DataFrame) -> str:
    """Build a script-generated Markdown report directly from validated DataFrames."""
    lines: list[str] = [
        "# BOSSNet Inference Summary",
        "",
        "Generated automatically by `Mohsin_Tahir/experiments/BOSSNet/plot_bossnet_results.py`.",
        "",
        "## Dataset Overview",
        "",
        "| Dataset | Spectra | $T_{\\mathrm{eff}}$ Min–Max (K) | Median $T_{\\mathrm{eff}}$ (K) | Median $\\log g$ | Median $[\\mathrm{Fe/H}]$ | Median RV (km/s) |",
        "| :--- | ---: | :--- | ---: | ---: | ---: | ---: |",
        (
            f"| SDSS (`Spectrum/*.fits`) | {len(sdss_df)} | "
            f"{sdss_df['Teff_K'].min():,.0f}–{sdss_df['Teff_K'].max():,.0f} | "
            f"{sdss_df['Teff_K'].median():,.0f} | "
            f"{sdss_df['logg'].median():.2f} | "
            f"{sdss_df['FeH'].median():.2f} | "
            f"{sdss_df['rv'].median():+.1f} |"
        ),
        (
            f"| LAMOST DR8 (`lamost_test/spectra/*.fits`) | {len(lam_df)} | "
            f"{lam_df['Teff_K'].min():,.0f}–{lam_df['Teff_K'].max():,.0f} | "
            f"{lam_df['Teff_K'].median():,.0f} | "
            f"{lam_df['logg'].median():.2f} | "
            f"{lam_df['FeH'].median():.2f} | "
            f"{lam_df['rv'].median():+.1f} |"
        ),
        "",
        "## LAMOST DR8 vs SpectralClassifier (RF)",
        "",
        "| Star ID | RF Subtype | RF `Total_O_Prob` | $T_{\\mathrm{eff}}$ (K) | $\\sigma_{T_{\\mathrm{eff}}}$ (K) | $\\log g$ | $[\\mathrm{Fe/H}]$ | RV (km/s) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for _, r in lam_df.sort_values("Teff_K", ascending=False).iterrows():
        rf_st = r["RF_ST"] if pd.notna(r["RF_ST"]) else "— (duplicate of `lamost_604403022`)"
        o_prob = f"{r['Total_O_Prob']:.4f}" if pd.notna(r["Total_O_Prob"]) else "—"
        lines.append(
            f"| `{r['star_id']}` | {rf_st} | {o_prob} | "
            f"{r['Teff_K']:,.0f} | {r['Teff_std_K']:,.0f} | "
            f"{r['logg']:.2f} | {r['FeH']:.2f} | {r['rv']:+.1f} |"
        )

    lines.extend(
        [
            "",
            "## SDSS Optical Spectra (`Spectrum/spec-*.fits`)",
            "",
            "| File | Subclass | `sn_median_all` | $T_{\\mathrm{eff}}$ (K) | $\\sigma_{T_{\\mathrm{eff}}}$ (K) | $\\log g$ | $[\\mathrm{Fe/H}]$ | RV (km/s) |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for _, r in sdss_df.sort_values("Teff_K", ascending=False).iterrows():
        lines.append(
            f"| `{r['filename']}` | {r['subclass']} | {r['sn_median_all']:.2f} | "
            f"{r['Teff_K']:,.0f} | {r['Teff_std_K']:,.0f} | "
            f"{r['logg']:.2f} | {r['FeH']:.2f} | {r['rv']:+.1f} |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    sdss_raw = load_and_validate_predictions(SDSS_PREDS_CSV, expected_rows=60)
    lam_raw = load_and_validate_predictions(LAMOST_PREDS_CSV, expected_rows=20)

    sn_df = pd.read_csv(SN_VALUES_CSV)
    sdss_df = sdss_raw.merge(
        sn_df[["filename", "plate", "mjd", "fiberid", "subclass", "sn_median_all"]],
        on="filename",
        how="left",
    )
    if sdss_df["sn_median_all"].isna().any():
        raise ValueError("Some SDSS prediction filenames did not match Spectrum/sn_values.csv")

    rf_df = pd.read_csv(RF_LAMOST_CSV)
    lam_df = lam_raw.merge(
        rf_df[["ID", "RF_ST", "Probability", "Total_O_Prob", "Total_B_Prob", "Confidence Level"]],
        left_on="star_id",
        right_on="ID",
        how="left",
    )
    lam_df["RF_Class"] = lam_df["RF_ST"].dropna().str[0]
    lam_df["RF_Class"] = lam_df["RF_Class"].reindex(lam_df.index)

    expected_rf_ids = set(rf_df["ID"])
    matched_ids = set(lam_df.loc[lam_df["ID"].notna(), "ID"])
    if expected_rf_ids != matched_ids:
        raise ValueError(f"LAMOST RF ID mismatch: missing={expected_rf_ids - matched_ids}")

    make_sdss_figure(sdss_df)
    make_lamost_figure(lam_df)

    md_path = RESULTS_DIR / "bossnet_summary.md"
    md_path.write_text(format_markdown_summary(sdss_df, lam_df), encoding="utf-8")
    print("GENERATED_BOSSNET_OUTPUTS_OK")


if __name__ == "__main__":
    main()
