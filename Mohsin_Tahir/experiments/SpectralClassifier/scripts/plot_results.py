"""Generate figure triples (CSV, PNG, PDF) for LAMOST and SDSS spectral classification results."""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

from plot_style import (
    BAR_ALPHA,
    BOX_EDGE_COLOR,
    BOX_FACE_COLOR,
    B_COLOR,
    COMPARISON_FIGSIZE,
    COMP_SUBPLOTS_ADJUST,
    CONFIDENCE_LEVELS,
    FONT_SIZES,
    FOOTER_Y,
    GRID_ALPHA,
    GRID_COLOR,
    HEATMAP_ANNOT_MIN,
    HEATMAP_CMAP,
    HEATMAP_DARK_TEXT_CUTOFF,
    HIGHLIGHT_EDGE_COLOR,
    HIGHLIGHT_LINEWIDTH,
    MATRIX_CELL_RGB,
    MODEL_COLORS,
    OB_PROB_THRESHOLD,
    O_COLOR,
    PROB_SUM_TOLERANCE,
    RASTER_DPI,
    RASTER_FORMAT,
    SINGLE_MODEL_FIGSIZE,
    SINGLE_SUBPLOTS_ADJUST,
    TEXT_DARK,
    TEXT_LIGHT,
    THRESHOLD_COMP_LINEWIDTH,
    THRESHOLD_LINEWIDTH,
    VECTOR_FORMAT,
    fmt_mean_prob,
    fmt_pct,
    fmt_prob,
)

CLASSES = ["O2-O6", "O7", "O8", "O9", "B0", "B1", "B2", "B3-B4", "B5-B7", "B8", "B9"]
O_CLASSES = {"O2-O6", "O7", "O8", "O9"}
B_CLASSES = {"B0", "B1", "B2", "B3-B4", "B5-B7", "B8", "B9"}

MODELS = [
    ("RF", "Classification_Results_RF.csv", "RF_ST", MODEL_COLORS["RF"]),
    ("KDE_RF", "Classification_Results_KDE_RF.csv", "KDE_RF_ST", MODEL_COLORS["KDE_RF"]),
    ("PRF", "Classification_Results_PRF.csv", "PRF_ST", MODEL_COLORS["PRF"]),
]

SCRIPT_REL_PATH = "Mohsin_Tahir/experiments/SpectralClassifier/scripts/plot_results.py"


def validate_class_partition() -> None:
    """Fail loudly if spectral-type class sets are inconsistent."""
    if set(CLASSES) != (O_CLASSES | B_CLASSES):
        raise AssertionError(
            f"CLASSES partition mismatch: {set(CLASSES)} != {O_CLASSES | B_CLASSES}"
        )
    if not O_CLASSES.isdisjoint(B_CLASSES):
        raise AssertionError(
            f"O_CLASSES and B_CLASSES overlap: {O_CLASSES & B_CLASSES}"
        )


def clean_catalog_label(raw_label: str) -> str:
    """Strip numeric catalog parentheticals like '(167771)' from SDSS subclass strings."""
    label = str(raw_label).strip()
    if "(" in label:
        label = label.split("(", 1)[0].strip()
    return label


def format_star_label(star_id: str, catalog_label: str | None = None) -> str:
    """Create a concise, readable star label optionally paired with its catalog class."""
    if star_id.startswith("sdss_"):
        parts = star_id.split("_")
        short_id = "_".join(parts[:3]) if len(parts) >= 3 else star_id
    else:
        short_id = star_id
    if catalog_label is None:
        return short_id
    return f"{short_id} [{catalog_label}]"


def catalog_coarse_group(cat_label: str) -> str:
    """Return 'OB', 'O', 'B', or 'OTHER' for a cleaned catalog subclass string."""
    upper = cat_label.upper()
    if upper == "OB":
        return "OB"
    if upper.startswith("O"):
        return "O"
    if upper.startswith("B"):
        return "B"
    return "OTHER"


def pred_coarse_group(pred_st: str) -> str:
    """Return 'O' or 'B' for a predicted spectral class."""
    return "O" if pred_st in O_CLASSES else "B"


def validate_required_columns(df: pd.DataFrame, required: list[str], source_path: Path) -> None:
    """Raise ValueError if any expected column is missing from an input CSV."""
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns {missing} in {source_path}")


def validate_model_dataframe(
    df: pd.DataFrame,
    bench_ids: list[str],
    st_col: str,
    model_csv_path: Path,
) -> None:
    """Validate star IDs, probability bounds, and predicted spectral classes loudly."""
    required_cols = ["ID", st_col, "Probability", "Total_O_Prob", "Total_B_Prob", "Confidence Level", *CLASSES]
    validate_required_columns(df, required_cols, model_csv_path)

    model_ids = df["ID"].astype(str).tolist()
    if len(model_ids) != len(set(model_ids)):
        raise ValueError(f"Duplicate star IDs found in {model_csv_path}")
    if set(model_ids) != set(bench_ids):
        missing_in_model = sorted(set(bench_ids) - set(model_ids))
        extra_in_model = sorted(set(model_ids) - set(bench_ids))
        raise ValueError(
            f"Star ID mismatch for {model_csv_path}: "
            f"missing={missing_in_model}, extra={extra_in_model}"
        )

    prob_cols = ["Probability", "Total_O_Prob", "Total_B_Prob", *CLASSES]
    for col in prob_cols:
        vals = pd.to_numeric(df[col], errors="raise").to_numpy(dtype=float)
        if not np.all(np.isfinite(vals)):
            raise ValueError(f"Non-finite values in column '{col}' of {model_csv_path}")
        if np.any((vals < 0.0) | (vals > 1.0)):
            raise ValueError(f"Out-of-range [0, 1] values in column '{col}' of {model_csv_path}")

    ob_sum = df["Total_O_Prob"].to_numpy(dtype=float) + df["Total_B_Prob"].to_numpy(dtype=float)
    max_dev = float(np.max(np.abs(ob_sum - 1.0)))
    if max_dev > PROB_SUM_TOLERANCE:
        raise ValueError(
            f"Total_O_Prob + Total_B_Prob deviates from 1.0 by {max_dev:.4f} in {model_csv_path}"
        )

    preds = df[st_col].astype(str).str.strip()
    invalid_preds = sorted(set(preds) - set(CLASSES))
    if invalid_preds:
        raise ValueError(f"Invalid predicted spectral classes {invalid_preds} in {model_csv_path}")


def load_dataset(base_dir: Path, cfg: dict) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Load and loudly validate the benchmark CSV and all three model result CSVs for a dataset."""
    bench_path = base_dir / cfg["benchmark_csv"]
    if not bench_path.is_file():
        raise FileNotFoundError(f"Missing benchmark CSV: {bench_path}")

    bench_df = pd.read_csv(bench_path)
    cat_col = cfg["catalog_col"]
    validate_required_columns(bench_df, ["ID", cat_col], bench_path)

    bench_df["ID"] = bench_df["ID"].astype(str)
    bench_ids = bench_df["ID"].tolist()
    if len(bench_ids) != len(set(bench_ids)):
        raise ValueError(f"Duplicate star IDs found in {bench_path}")

    bench_df["raw_cat"] = bench_df[cat_col].astype(str).str.strip()
    bench_df["clean_cat"] = bench_df["raw_cat"].map(clean_catalog_label)

    model_dfs: dict[str, pd.DataFrame] = {}
    for model_name, filename, st_col, _ in MODELS:
        model_path = base_dir / cfg["results_dir"] / filename
        if not model_path.is_file():
            raise FileNotFoundError(f"Missing model result CSV: {model_path}")

        df = pd.read_csv(model_path)
        df["ID"] = df["ID"].astype(str)
        validate_model_dataframe(df, bench_ids, st_col, model_path)

        df[st_col] = df[st_col].astype(str).str.strip()
        df = df.merge(bench_df[["ID", "raw_cat", "clean_cat"]], on="ID", how="left", validate="one_to_one")
        if df["clean_cat"].isna().any():
            raise ValueError(f"Unmatched star IDs after merge for {model_path}")
        model_dfs[model_name] = df

    return bench_df, model_dfs


def write_generated_csv(df: pd.DataFrame, out_path: Path, metadata_lines: list[str]) -> None:
    """Write a self-contained generated CSV with provenance comments above the header."""
    header_block = "\n".join(
        [
            "# AUTO-GENERATED — DO NOT HAND-EDIT",
            *[line if line.startswith("#") else f"# {line}" for line in metadata_lines],
        ]
    )
    csv_body = df.to_csv(index=False, lineterminator="\n")
    out_path.write_text(f"{header_block}\n{csv_body}", encoding="utf-8")


def save_figure_triple(
    fig: plt.Figure,
    data_df: pd.DataFrame,
    out_dir: Path,
    stem: str,
    csv_filename: str,
    provenance_footer: str,
    png_metadata: dict[str, str],
    pdf_metadata: dict[str, str],
    csv_metadata_lines: list[str],
) -> tuple[Path, Path, Path]:
    """Emit the source CSV, raster PNG, and vector PDF from one script run."""
    csv_path = out_dir / csv_filename
    png_path = out_dir / f"{stem}.{RASTER_FORMAT}"
    pdf_path = out_dir / f"{stem}.{VECTOR_FORMAT}"

    write_generated_csv(data_df, csv_path, csv_metadata_lines)

    fig.text(
        0.5,
        FOOTER_Y,
        provenance_footer,
        ha="center",
        va="bottom",
        fontsize=FONT_SIZES["footer"],
        color=TEXT_DARK,
    )
    fig.savefig(png_path, format=RASTER_FORMAT, dpi=RASTER_DPI, metadata=png_metadata)
    fig.savefig(pdf_path, format=VECTOR_FORMAT, metadata=pdf_metadata)
    plt.close(fig)
    return csv_path, png_path, pdf_path


def build_single_model_export_df(df: pd.DataFrame, st_col: str) -> pd.DataFrame:
    """Build the exact source-of-truth table plotted for a single model figure."""
    export_df = pd.DataFrame(
        {
            "ID": df["ID"],
            "catalog_class_raw": df["raw_cat"],
            "catalog_class_clean": df["clean_cat"],
            st_col: df[st_col],
            "pred_coarse_group": df[st_col].map(pred_coarse_group),
            "Confidence Level": df["Confidence Level"],
            "Probability": df["Probability"],
            "Total_O_Prob": df["Total_O_Prob"],
            "Total_B_Prob": df["Total_B_Prob"],
        }
    )
    for cls_name in CLASSES:
        export_df[cls_name] = df[cls_name]
    return export_df


def plot_single_model(
    df: pd.DataFrame,
    model_name: str,
    csv_name: str,
    st_col: str,
    cfg: dict,
    dataset_title: str,
    out_dir: Path,
    generated_at: str,
) -> tuple[Path, Path, Path]:
    """Render per-model heatmap, O-vs-B probability bars, and predicted class distribution."""
    n_stars = len(df)
    probs = df[CLASSES].to_numpy(dtype=float)
    y_labels = [format_star_label(r["ID"], r["clean_cat"]) for _, r in df.iterrows()]

    fig = plt.figure(figsize=SINGLE_MODEL_FIGSIZE, dpi=RASTER_DPI)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1.0], height_ratios=[1.35, 1.0], wspace=0.38, hspace=0.36)

    ax_hm = fig.add_subplot(gs[:, 0])
    ax_ob = fig.add_subplot(gs[0, 1])
    ax_dist = fig.add_subplot(gs[1, 1])

    im = ax_hm.imshow(probs, aspect="auto", cmap=HEATMAP_CMAP, vmin=0.0, vmax=1.0)
    cbar = fig.colorbar(im, ax=ax_hm, fraction=0.030, pad=0.02)
    cbar.set_label("Class Probability", fontsize=FONT_SIZES["axis_label"], labelpad=8)

    ax_hm.set_xticks(np.arange(len(CLASSES)))
    ax_hm.set_xticklabels(CLASSES, rotation=35, ha="right", fontsize=FONT_SIZES["tick_major"], fontweight="bold")
    ax_hm.set_yticks(np.arange(n_stars))
    ax_hm.set_yticklabels(y_labels, fontsize=FONT_SIZES["tick_star_hm"])
    ax_hm.set_xlabel("Spectral Class (Hottest -> Coolest)", fontsize=FONT_SIZES["heatmap_axis_label"], fontweight="bold")
    ax_hm.set_ylabel("Star ID [Catalog Class]", fontsize=FONT_SIZES["heatmap_axis_label"], fontweight="bold")
    ax_hm.set_title("11-Class Posterior Probability Heatmap", fontsize=FONT_SIZES["heatmap_title"], fontweight="bold", pad=10)

    ax_hm.set_xticks(np.arange(-0.5, len(CLASSES), 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n_stars, 1), minor=True)
    ax_hm.grid(which="minor", color=GRID_COLOR, linestyle="-", linewidth=0.6)
    ax_hm.tick_params(which="minor", bottom=False, left=False)

    for i in range(n_stars):
        pred_cls = str(df.iloc[i][st_col]).strip()
        for j, cls_name in enumerate(CLASSES):
            val = probs[i, j]
            if val >= HEATMAP_ANNOT_MIN:
                txt_color = TEXT_LIGHT if val >= HEATMAP_DARK_TEXT_CUTOFF else TEXT_DARK
                weight = "bold" if cls_name == pred_cls else "normal"
                ax_hm.text(
                    j,
                    i,
                    fmt_prob(val),
                    ha="center",
                    va="center",
                    color=txt_color,
                    fontsize=FONT_SIZES["cell_text"],
                    fontweight=weight,
                )
        if pred_cls in CLASSES:
            j_pred = CLASSES.index(pred_cls)
            rect = mpatches.Rectangle(
                (j_pred - 0.5, i - 0.5),
                1.0,
                1.0,
                fill=False,
                edgecolor=HIGHLIGHT_EDGE_COLOR,
                linewidth=HIGHLIGHT_LINEWIDTH,
            )
            ax_hm.add_patch(rect)

    highlight_proxy = mpatches.Patch(
        facecolor="none",
        edgecolor=HIGHLIGHT_EDGE_COLOR,
        linewidth=HIGHLIGHT_LINEWIDTH,
        label="Predicted Class",
    )
    ax_hm.legend(
        handles=[highlight_proxy],
        loc="upper right",
        bbox_to_anchor=(1.0, 1.06),
        frameon=True,
        fontsize=FONT_SIZES["legend"],
    )

    y_pos = np.arange(n_stars)
    o_probs = df["Total_O_Prob"].to_numpy(dtype=float)
    b_probs = df["Total_B_Prob"].to_numpy(dtype=float)

    ax_ob.barh(y_pos, o_probs, color=O_COLOR, height=0.72, label="Total O Prob")
    ax_ob.barh(y_pos, b_probs, left=o_probs, color=B_COLOR, height=0.72, label="Total B Prob")
    ax_ob.axvline(
        OB_PROB_THRESHOLD,
        color=TEXT_DARK,
        linestyle="--",
        linewidth=THRESHOLD_LINEWIDTH,
        alpha=0.85,
        label=f"{fmt_prob(OB_PROB_THRESHOLD)} Threshold",
    )
    ax_ob.set_xlim(0.0, 1.0)
    ax_ob.set_ylim(-0.5, n_stars - 0.5)
    ax_ob.invert_yaxis()
    ax_ob.set_yticks(y_pos)
    ax_ob.set_yticklabels([format_star_label(s) for s in df["ID"]], fontsize=FONT_SIZES["tick_star_ob"])
    ax_ob.set_xlabel("Probability", fontsize=FONT_SIZES["axis_label"], fontweight="bold")
    ax_ob.set_title("Total O vs. Total B Probability per Star", fontsize=FONT_SIZES["panel_title"], fontweight="bold", pad=8)
    ax_ob.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, fontsize=FONT_SIZES["legend"], frameon=True)
    ax_ob.grid(axis="x", linestyle=":", alpha=GRID_ALPHA)

    x_cls = np.arange(len(CLASSES))
    bottoms = np.zeros(len(CLASSES), dtype=int)
    for conf_name, conf_color in CONFIDENCE_LEVELS:
        counts = np.array(
            [
                int(((df[st_col] == cls_name) & (df["Confidence Level"] == conf_name)).sum())
                for cls_name in CLASSES
            ]
        )
        ax_dist.bar(x_cls, counts, bottom=bottoms, color=conf_color, width=0.68, label=conf_name, edgecolor=GRID_COLOR)
        bottoms += counts

    for idx_c, total_c in enumerate(bottoms):
        if total_c > 0:
            ax_dist.text(
                idx_c,
                total_c + 0.12,
                str(int(total_c)),
                ha="center",
                va="bottom",
                fontsize=FONT_SIZES["bar_label"],
                fontweight="bold",
            )

    ax_dist.set_xticks(x_cls)
    ax_dist.set_xticklabels(CLASSES, rotation=35, ha="right", fontsize=FONT_SIZES["tick_minor"])
    ax_dist.set_ylabel("Star Count", fontsize=FONT_SIZES["axis_label"], fontweight="bold")
    ax_dist.set_ylim(0, max(int(bottoms.max()), 1) + 2.3)
    ax_dist.set_title("Predicted Subtype Counts by Confidence Level", fontsize=FONT_SIZES["panel_title"], fontweight="bold", pad=8)
    ax_dist.legend(loc="upper right", fontsize=FONT_SIZES["legend_small"], frameon=True)
    ax_dist.grid(axis="y", linestyle=":", alpha=GRID_ALPHA)

    n_o = int(df[st_col].isin(O_CLASSES).sum())
    n_b = int(df[st_col].isin(B_CLASSES).sum())
    mean_prob = float(df["Probability"].mean())
    summary_text = f"Predicted O: {n_o} | B: {n_b}\nMean Top Prob: {fmt_mean_prob(mean_prob)}"
    ax_dist.text(
        0.02,
        0.95,
        summary_text,
        transform=ax_dist.transAxes,
        va="top",
        ha="left",
        fontsize=FONT_SIZES["summary_box"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BOX_FACE_COLOR, edgecolor=BOX_EDGE_COLOR),
    )

    fig.suptitle(
        f"{dataset_title} — {model_name} Classification Results",
        fontsize=FONT_SIZES["suptitle"],
        fontweight="bold",
        y=0.97,
    )
    fig.subplots_adjust(**SINGLE_SUBPLOTS_ADJUST)

    stem = csv_name.removesuffix(".csv")
    plot_csv_name = f"{stem}_plot_data.csv"
    export_df = build_single_model_export_df(df, st_col)
    source_inputs = f"{cfg['benchmark_csv'].as_posix()}, {(cfg['results_dir'] / csv_name).as_posix()}"
    footer = (
        f"Source: {plot_csv_name} | Upstream: {csv_name} + {cfg['benchmark_csv'].name} | "
        f"N={n_stars} | Threshold={fmt_prob(OB_PROB_THRESHOLD)} | Generated: {generated_at}"
    )
    title_str = f"{dataset_title} - {model_name} Classification Results"
    png_metadata = {
        "Title": title_str,
        "Software": SCRIPT_REL_PATH,
        "Source": source_inputs,
        "Creation Time": generated_at,
    }
    pdf_metadata = {
        "Title": title_str,
        "Subject": f"SpectralClassifier {model_name} classification results for {dataset_title}",
        "Creator": SCRIPT_REL_PATH,
        "Keywords": f"{cfg['key']}, {model_name}, O/B stars, {plot_csv_name}",
    }
    csv_metadata_lines = [
        f"generated_by: {SCRIPT_REL_PATH}",
        f"generated_at: {generated_at}",
        f"dataset: {dataset_title}",
        f"model: {model_name}",
        f"n_stars: {n_stars}",
        f"ob_prob_threshold: {fmt_prob(OB_PROB_THRESHOLD)}",
        f"source_inputs: {source_inputs}",
    ]
    return save_figure_triple(
        fig,
        export_df,
        out_dir,
        stem,
        plot_csv_name,
        footer,
        png_metadata,
        pdf_metadata,
        csv_metadata_lines,
    )


def plot_model_comparison(
    bench_df: pd.DataFrame,
    model_dfs: dict[str, pd.DataFrame],
    cfg: dict,
    dataset_title: str,
    out_dir: Path,
    generated_at: str,
) -> tuple[Path, Path, Path, Path]:
    """Render a 4-panel comparison across RF, KDE_RF, and PRF and emit its CSVs, PNG, and PDF."""
    fig = plt.figure(figsize=COMPARISON_FIGSIZE, dpi=RASTER_DPI)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.15], height_ratios=[1.0, 1.25], wspace=0.22, hspace=0.34)

    ax_dist = fig.add_subplot(gs[0, 0])
    ax_oprob = fig.add_subplot(gs[0, 1])
    ax_mat = fig.add_subplot(gs[1, 0])
    ax_sum = fig.add_subplot(gs[1, 1])

    x_cls = np.arange(len(CLASSES))
    width = 0.26
    max_count = 0
    for idx_m, (model_name, _, st_col, m_color) in enumerate(MODELS):
        df = model_dfs[model_name]
        counts = np.array([int((df[st_col] == cls_name).sum()) for cls_name in CLASSES])
        max_count = max(max_count, int(counts.max()))
        offset = (idx_m - 1) * width
        bars = ax_dist.bar(x_cls + offset, counts, width=width, color=m_color, label=model_name, alpha=BAR_ALPHA)
        for b_rect, cnt in zip(bars, counts):
            if cnt > 0:
                ax_dist.text(
                    b_rect.get_x() + b_rect.get_width() / 2,
                    cnt + 0.08,
                    str(cnt),
                    ha="center",
                    va="bottom",
                    fontsize=FONT_SIZES["bar_label_small"],
                )

    ax_dist.set_xticks(x_cls)
    ax_dist.set_xticklabels(CLASSES, rotation=35, ha="right", fontsize=FONT_SIZES["tick_minor"])
    ax_dist.set_ylabel("Star Count", fontsize=FONT_SIZES["axis_label"], fontweight="bold")
    ax_dist.set_ylim(0, max_count + 1.5)
    ax_dist.set_title("A. Predicted Spectral-Type Distribution Across Models", fontsize=FONT_SIZES["panel_title"], fontweight="bold", pad=8)
    ax_dist.legend(loc="upper right", fontsize=FONT_SIZES["legend_comp"], frameon=True)
    ax_dist.grid(axis="y", linestyle=":", alpha=GRID_ALPHA)

    star_ids = list(bench_df["ID"])
    n_stars = len(star_ids)
    x_stars = np.arange(n_stars)
    short_ids = [format_star_label(sid) for sid in star_ids]
    bar_w = 0.26
    indexed_dfs = {
        model_name: model_dfs[model_name].set_index("ID").loc[star_ids]
        for model_name, _, _, _ in MODELS
    }
    for idx_m, (model_name, _, _, m_color) in enumerate(MODELS):
        o_vals = indexed_dfs[model_name]["Total_O_Prob"].to_numpy(dtype=float)
        ax_oprob.bar(x_stars + (idx_m - 1) * bar_w, o_vals, width=bar_w, color=m_color, label=model_name, alpha=BAR_ALPHA)

    ax_oprob.axhline(
        OB_PROB_THRESHOLD,
        color=HIGHLIGHT_EDGE_COLOR,
        linestyle="--",
        linewidth=THRESHOLD_COMP_LINEWIDTH,
        label=f"{fmt_prob(OB_PROB_THRESHOLD)} O/B Threshold",
    )
    ax_oprob.set_xticks(x_stars)
    ax_oprob.set_xticklabels(short_ids, rotation=55, ha="right", fontsize=FONT_SIZES["tick_star_comp"])
    ax_oprob.set_ylabel("Total O Probability", fontsize=FONT_SIZES["axis_label"], fontweight="bold")
    ax_oprob.set_ylim(0.0, 1.05)
    ax_oprob.set_title("B. Star-by-Star Total_O_Prob Comparison", fontsize=FONT_SIZES["panel_title"], fontweight="bold", pad=8)
    ax_oprob.legend(loc="upper right", ncol=2, fontsize=FONT_SIZES["legend_oprob"], frameon=True)
    ax_oprob.grid(axis="y", linestyle=":", alpha=GRID_ALPHA)

    cols = ["Catalog", "RF", "KDE_RF", "PRF"]
    n_cols = len(cols)
    cell_colors = np.zeros((n_stars, n_cols, 3), dtype=float)
    cell_texts = []

    rgb_o = np.array(MATRIX_CELL_RGB["O"])
    rgb_b = np.array(MATRIX_CELL_RGB["B"])
    rgb_ob = np.array(MATRIX_CELL_RGB["OB"])

    raw_cat_map = dict(zip(bench_df["ID"], bench_df["raw_cat"]))
    cat_map = dict(zip(bench_df["ID"], bench_df["clean_cat"]))
    pred_maps = {
        m_name: dict(zip(model_dfs[m_name]["ID"], model_dfs[m_name][st_col]))
        for m_name, _, st_col, _ in MODELS
    }

    comparison_rows = []
    consensus_count = 0
    for i, sid in enumerate(star_ids):
        raw_cat_lbl = raw_cat_map[sid]
        cat_lbl = cat_map[sid]
        rf_lbl = pred_maps["RF"][sid]
        kde_lbl = pred_maps["KDE_RF"][sid]
        prf_lbl = pred_maps["PRF"][sid]
        agree_3 = rf_lbl == kde_lbl == prf_lbl
        if agree_3:
            consensus_count += 1

        row_texts = [cat_lbl, rf_lbl, kde_lbl, prf_lbl]
        cell_texts.append(row_texts)

        cat_grp = catalog_coarse_group(cat_lbl)
        cell_colors[i, 0] = rgb_o if cat_grp == "O" else (rgb_b if cat_grp == "B" else rgb_ob)
        for c_idx, pred_lbl in enumerate([rf_lbl, kde_lbl, prf_lbl], start=1):
            cell_colors[i, c_idx] = rgb_o if pred_coarse_group(pred_lbl) == "O" else rgb_b

        comparison_rows.append(
            {
                "ID": sid,
                "catalog_class_raw": raw_cat_lbl,
                "catalog_class_clean": cat_lbl,
                "catalog_coarse_group": cat_grp,
                "RF_ST": rf_lbl,
                "KDE_RF_ST": kde_lbl,
                "PRF_ST": prf_lbl,
                "exact_3_model_consensus": bool(agree_3),
                "RF_Total_O_Prob": float(indexed_dfs["RF"].loc[sid, "Total_O_Prob"]),
                "KDE_RF_Total_O_Prob": float(indexed_dfs["KDE_RF"].loc[sid, "Total_O_Prob"]),
                "PRF_Total_O_Prob": float(indexed_dfs["PRF"].loc[sid, "Total_O_Prob"]),
            }
        )

    ax_mat.imshow(cell_colors, aspect="auto")
    ax_mat.set_xticks(np.arange(n_cols))
    ax_mat.set_xticklabels(cols, fontsize=FONT_SIZES["axis_label"], fontweight="bold")
    ax_mat.set_yticks(np.arange(n_stars))
    ax_mat.set_yticklabels(short_ids, fontsize=FONT_SIZES["tick_star_mat"])
    ax_mat.set_title(
        f"C. Predicted Spectral Class Matrix (Exact 3-Model Consensus: {consensus_count}/{n_stars})",
        fontsize=FONT_SIZES["panel_title"],
        fontweight="bold",
        pad=8,
    )

    ax_mat.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax_mat.set_yticks(np.arange(-0.5, n_stars, 1), minor=True)
    ax_mat.grid(which="minor", color=GRID_COLOR, linestyle="-", linewidth=1.0)
    ax_mat.tick_params(which="minor", bottom=False, left=False)

    for i in range(n_stars):
        agree_3 = cell_texts[i][1] == cell_texts[i][2] == cell_texts[i][3]
        for j in range(n_cols):
            weight = "bold" if (j > 0 and agree_3) else "normal"
            ax_mat.text(
                j,
                i,
                cell_texts[i][j],
                ha="center",
                va="center",
                fontsize=FONT_SIZES["cell_text_mat"],
                fontweight=weight,
                color=TEXT_DARK,
            )

    cat_patches = [
        mpatches.Patch(facecolor=rgb_o, edgecolor=BOX_EDGE_COLOR, label="O-type"),
        mpatches.Patch(facecolor=rgb_b, edgecolor=BOX_EDGE_COLOR, label="B-type"),
        mpatches.Patch(facecolor=rgb_ob, edgecolor=BOX_EDGE_COLOR, label="OB (Catalog)"),
    ]
    ax_mat.legend(
        handles=cat_patches,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.07),
        ncol=3,
        fontsize=FONT_SIZES["legend"],
        frameon=True,
    )

    metric_names = ["O-type %", "B-type %", "Mean Top Prob %", "Catalog O/B Agree %"]
    x_met = np.arange(len(metric_names))
    w_met = 0.25
    summary_lines = []
    summary_rows = []
    has_ob = any(catalog_coarse_group(c) == "OB" for c in cat_map.values())
    unambig_n = sum(1 for c in cat_map.values() if catalog_coarse_group(c) in {"O", "B"})

    for idx_m, (model_name, _, st_col, m_color) in enumerate(MODELS):
        df = model_dfs[model_name]
        n_o = int(df[st_col].isin(O_CLASSES).sum())
        n_b = int(df[st_col].isin(B_CLASSES).sum())
        o_pct = 100.0 * n_o / n_stars
        b_pct = 100.0 * n_b / n_stars
        mean_p_pct = 100.0 * float(df["Probability"].mean())

        agree_all = 0
        agree_unambig = 0
        for _, row in df.iterrows():
            c_grp = catalog_coarse_group(row["clean_cat"])
            p_grp = pred_coarse_group(row[st_col])
            if c_grp == "OB":
                agree_all += 1
            elif c_grp == p_grp:
                agree_all += 1
                agree_unambig += 1

        agree_pct = 100.0 * agree_all / n_stars
        unambig_pct = 100.0 * agree_unambig / unambig_n if unambig_n > 0 else np.nan
        vals = [o_pct, b_pct, mean_p_pct, agree_pct]
        bars = ax_sum.bar(x_met + (idx_m - 1) * w_met, vals, width=w_met, color=m_color, label=model_name, alpha=BAR_ALPHA)
        for b_rect, v in zip(bars, vals):
            ax_sum.text(
                b_rect.get_x() + b_rect.get_width() / 2,
                v + 1.2,
                fmt_pct(v),
                ha="center",
                va="bottom",
                fontsize=FONT_SIZES["bar_label_pct"],
                rotation=0,
            )

        if has_ob:
            summary_lines.append(
                f"{model_name:<6}: O={n_o:2d}, B={n_b:2d}, P={fmt_pct(mean_p_pct):>5}, "
                f"Agree={agree_all}/{n_stars} ({fmt_pct(unambig_pct)} ex-OB)"
            )
        else:
            summary_lines.append(
                f"{model_name:<6}: O={n_o:2d}, B={n_b:2d}, P={fmt_pct(mean_p_pct):>5}, "
                f"Agree={agree_all}/{n_stars} ({fmt_pct(agree_pct)})"
            )

        summary_rows.append(
            {
                "model": model_name,
                "n_stars": n_stars,
                "n_o": n_o,
                "n_b": n_b,
                "o_pct": round(o_pct, 4),
                "b_pct": round(b_pct, 4),
                "mean_top_prob_pct": round(mean_p_pct, 4),
                "catalog_ob_agree_count": agree_all,
                "catalog_ob_agree_pct": round(agree_pct, 4),
                "unambiguous_count": unambig_n,
                "unambiguous_agree_count": agree_unambig,
                "unambiguous_agree_pct": round(unambig_pct, 4) if unambig_n > 0 else "",
            }
        )

    ax_sum.set_xticks(x_met)
    ax_sum.set_xticklabels(metric_names, fontsize=FONT_SIZES["tick_major"], fontweight="bold")
    ax_sum.set_ylabel("Percentage (%)", fontsize=FONT_SIZES["axis_label"], fontweight="bold")
    ax_sum.set_ylim(0, 142)
    ax_sum.set_title("D. Model Summary Metrics & Catalog O/B Agreement", fontsize=FONT_SIZES["panel_title"], fontweight="bold", pad=8)
    ax_sum.legend(loc="upper right", ncol=3, fontsize=FONT_SIZES["legend_oprob"], frameon=True)
    ax_sum.grid(axis="y", linestyle=":", alpha=GRID_ALPHA)

    ax_sum.text(
        0.015,
        0.96,
        "\n".join(summary_lines),
        transform=ax_sum.transAxes,
        va="top",
        ha="left",
        family="monospace",
        fontsize=FONT_SIZES["summary_box_mono"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BOX_FACE_COLOR, edgecolor=BOX_EDGE_COLOR),
    )

    fig.suptitle(
        f"{dataset_title} — 3-Model Comparison (RF vs. KDE_RF vs. PRF)",
        fontsize=FONT_SIZES["suptitle_comparison"],
        fontweight="bold",
        y=0.97,
    )
    fig.subplots_adjust(**COMP_SUBPLOTS_ADJUST)

    stem = cfg["comparison_name"].removesuffix(".png")
    comp_csv_name = f"{stem}.csv"
    summary_csv_name = f"{stem}_summary.csv"
    source_inputs = ", ".join(
        [
            cfg["benchmark_csv"].as_posix(),
            *[(cfg["results_dir"] / fname).as_posix() for _, fname, _, _ in MODELS],
        ]
    )

    summary_df = pd.DataFrame(summary_rows)
    summary_csv_path = out_dir / summary_csv_name
    write_generated_csv(
        summary_df,
        summary_csv_path,
        [
            f"generated_by: {SCRIPT_REL_PATH}",
            f"generated_at: {generated_at}",
            f"dataset: {dataset_title}",
            f"n_stars: {n_stars}",
            f"exact_3_model_consensus: {consensus_count}/{n_stars}",
            f"ob_prob_threshold: {fmt_prob(OB_PROB_THRESHOLD)}",
            f"source_inputs: {source_inputs}",
        ],
    )

    comparison_df = pd.DataFrame(comparison_rows)
    footer = (
        f"Source: {comp_csv_name} + {summary_csv_name} | N={n_stars} | "
        f"3-Model Consensus={consensus_count}/{n_stars} | Threshold={fmt_prob(OB_PROB_THRESHOLD)} | Generated: {generated_at}"
    )
    title_str = f"{dataset_title} - 3-Model Comparison (RF vs. KDE_RF vs. PRF)"
    png_metadata = {
        "Title": title_str,
        "Software": SCRIPT_REL_PATH,
        "Source": source_inputs,
        "Creation Time": generated_at,
    }
    pdf_metadata = {
        "Title": title_str,
        "Subject": f"SpectralClassifier 3-model comparison for {dataset_title}",
        "Creator": SCRIPT_REL_PATH,
        "Keywords": f"{cfg['key']}, RF, KDE_RF, PRF, {comp_csv_name}",
    }
    csv_metadata_lines = [
        f"generated_by: {SCRIPT_REL_PATH}",
        f"generated_at: {generated_at}",
        f"dataset: {dataset_title}",
        f"n_stars: {n_stars}",
        f"exact_3_model_consensus: {consensus_count}/{n_stars}",
        f"ob_prob_threshold: {fmt_prob(OB_PROB_THRESHOLD)}",
        f"summary_metrics_file: {summary_csv_name}",
        *[f"summary_{line}" for line in summary_lines],
        f"source_inputs: {source_inputs}",
    ]
    csv_path, png_path, pdf_path = save_figure_triple(
        fig,
        comparison_df,
        out_dir,
        stem,
        comp_csv_name,
        footer,
        png_metadata,
        pdf_metadata,
        csv_metadata_lines,
    )
    return csv_path, png_path, pdf_path, summary_csv_path


def main() -> None:
    validate_class_partition()
    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    base_dir = Path(__file__).resolve().parent.parent
    datasets = [
        {
            "key": "lamost",
            "dataset_label": "LAMOST DR10",
            "results_dir": Path("results/lamost_stars"),
            "benchmark_csv": Path("lamost_test/lamost_benchmark.csv"),
            "catalog_col": "LAMOST_subclass",
            "comparison_name": "Model_Comparison_lamost.png",
        },
        {
            "key": "sdss",
            "dataset_label": "SDSS",
            "results_dir": Path("results/sdss_20_stars"),
            "benchmark_csv": Path("sdss_test/sdss_20_stars_benchmark.csv"),
            "catalog_col": "SDSS_subclass",
            "comparison_name": "Model_Comparison_sdss.png",
        },
    ]

    for cfg in datasets:
        bench_df, model_dfs = load_dataset(base_dir, cfg)
        dataset_title = f"{cfg['dataset_label']} ({len(bench_df)} Stars)"
        out_dir = base_dir / cfg["results_dir"]
        os.makedirs(out_dir, exist_ok=True)

        for model_name, csv_name, st_col, _ in MODELS:
            csv_path, png_path, pdf_path = plot_single_model(
                model_dfs[model_name],
                model_name,
                csv_name,
                st_col,
                cfg,
                dataset_title,
                out_dir,
                generated_at,
            )
            print(f"Saved triple: {csv_path}, {png_path}, {pdf_path}")

        comp_csv, comp_png, comp_pdf, sum_csv = plot_model_comparison(
            bench_df,
            model_dfs,
            cfg,
            dataset_title,
            out_dir,
            generated_at,
        )
        print(f"Saved triple: {comp_csv}, {comp_png}, {comp_pdf} (+ {sum_csv})")


if __name__ == "__main__":
    main()
