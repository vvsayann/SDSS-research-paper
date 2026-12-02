"""Generate graphical representations for LAMOST and SDSS spectral classification results."""

import os
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

CLASSES = ["O2-O6", "O7", "O8", "O9", "B0", "B1", "B2", "B3-B4", "B5-B7", "B8", "B9"]
O_CLASSES = {"O2-O6", "O7", "O8", "O9"}
B_CLASSES = {"B0", "B1", "B2", "B3-B4", "B5-B7", "B8", "B9"}

MODELS = [
    ("RF", "Classification_Results_RF.csv", "RF_ST", "#1f77b4"),
    ("KDE_RF", "Classification_Results_KDE_RF.csv", "KDE_RF_ST", "#2ca02c"),
    ("PRF", "Classification_Results_PRF.csv", "PRF_ST", "#9467bd"),
]

CONFIDENCE_LEVELS = [
    ("Strong Candidate", "#1a7f37"),
    ("Good Candidate", "#2b6cb0"),
    ("Candidate", "#a0aec0"),
]

O_COLOR = "#2b6cb0"
B_COLOR = "#dd6b20"
OB_COLOR = "#718096"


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


def load_dataset(base_dir: Path, cfg: dict) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Load the benchmark CSV and all three model result CSVs for a dataset."""
    bench_df = pd.read_csv(base_dir / cfg["benchmark_csv"])
    cat_col = cfg["catalog_col"]
    bench_df["clean_cat"] = bench_df[cat_col].map(clean_catalog_label)

    model_dfs = {}
    for model_name, filename, _, _ in MODELS:
        df = pd.read_csv(base_dir / cfg["results_dir"] / filename)
        df = df.merge(bench_df[["ID", "clean_cat"]], on="ID", how="left")
        df["clean_cat"] = df["clean_cat"].fillna("?")
        model_dfs[model_name] = df
    return bench_df, model_dfs


def plot_single_model(
    df: pd.DataFrame,
    model_name: str,
    st_col: str,
    dataset_title: str,
    out_path: Path,
) -> None:
    """Render per-model heatmap, O-vs-B probability bars, and predicted class distribution."""
    n_stars = len(df)
    probs = df[CLASSES].to_numpy(dtype=float)
    y_labels = [format_star_label(r["ID"], r["clean_cat"]) for _, r in df.iterrows()]

    fig = plt.figure(figsize=(18, 10), dpi=200)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1.0], height_ratios=[1.35, 1.0], wspace=0.38, hspace=0.36)

    ax_hm = fig.add_subplot(gs[:, 0])
    ax_ob = fig.add_subplot(gs[0, 1])
    ax_dist = fig.add_subplot(gs[1, 1])

    # Left panel: 11-class probability heatmap
    im = ax_hm.imshow(probs, aspect="auto", cmap="YlGnBu", vmin=0.0, vmax=1.0)
    cbar = fig.colorbar(im, ax=ax_hm, fraction=0.030, pad=0.02)
    cbar.set_label("Class Probability", fontsize=10, labelpad=8)

    ax_hm.set_xticks(np.arange(len(CLASSES)))
    ax_hm.set_xticklabels(CLASSES, rotation=35, ha="right", fontsize=9.5, fontweight="bold")
    ax_hm.set_yticks(np.arange(n_stars))
    ax_hm.set_yticklabels(y_labels, fontsize=8.8)
    ax_hm.set_xlabel("Spectral Class (Hottest -> Coolest)", fontsize=10.5, fontweight="bold")
    ax_hm.set_ylabel("Star ID [Catalog Class]", fontsize=10.5, fontweight="bold")
    ax_hm.set_title("11-Class Posterior Probability Heatmap", fontsize=12, fontweight="bold", pad=10)

    # Subtle grid between cells
    ax_hm.set_xticks(np.arange(-0.5, len(CLASSES), 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n_stars, 1), minor=True)
    ax_hm.grid(which="minor", color="white", linestyle="-", linewidth=0.6)
    ax_hm.tick_params(which="minor", bottom=False, left=False)

    # Cell annotations and predicted class highlight box
    for i in range(n_stars):
        pred_cls = str(df.iloc[i][st_col]).strip()
        for j, cls_name in enumerate(CLASSES):
            val = probs[i, j]
            if val >= 0.05:
                txt_color = "white" if val >= 0.52 else "#1a202c"
                weight = "bold" if cls_name == pred_cls else "normal"
                ax_hm.text(
                    j,
                    i,
                    f"{val:.2f}",
                    ha="center",
                    va="center",
                    color=txt_color,
                    fontsize=7.8,
                    fontweight=weight,
                )
        if pred_cls in CLASSES:
            j_pred = CLASSES.index(pred_cls)
            rect = mpatches.Rectangle(
                (j_pred - 0.5, i - 0.5),
                1.0,
                1.0,
                fill=False,
                edgecolor="#e53e3e",
                linewidth=2.0,
            )
            ax_hm.add_patch(rect)

    highlight_proxy = mpatches.Patch(facecolor="none", edgecolor="#e53e3e", linewidth=2.0, label="Predicted Class")
    ax_hm.legend(handles=[highlight_proxy], loc="upper right", bbox_to_anchor=(1.0, 1.06), frameon=True, fontsize=8.5)

    # Top-right panel: Total_O_Prob vs Total_B_Prob horizontal stacked bar chart
    y_pos = np.arange(n_stars)
    o_probs = df["Total_O_Prob"].to_numpy(dtype=float)
    b_probs = df["Total_B_Prob"].to_numpy(dtype=float)

    ax_ob.barh(y_pos, o_probs, color=O_COLOR, height=0.72, label="Total O Prob")
    ax_ob.barh(y_pos, b_probs, left=o_probs, color=B_COLOR, height=0.72, label="Total B Prob")
    ax_ob.axvline(0.50, color="#1a202c", linestyle="--", linewidth=1.2, alpha=0.85, label="0.50 Threshold")
    ax_ob.set_xlim(0.0, 1.0)
    ax_ob.set_ylim(-0.5, n_stars - 0.5)
    ax_ob.invert_yaxis()
    ax_ob.set_yticks(y_pos)
    ax_ob.set_yticklabels([format_star_label(s) for s in df["ID"]], fontsize=7.6)
    ax_ob.set_xlabel("Probability", fontsize=10, fontweight="bold")
    ax_ob.set_title("Total O vs. Total B Probability per Star", fontsize=11.5, fontweight="bold", pad=8)
    ax_ob.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, fontsize=8.5, frameon=True)
    ax_ob.grid(axis="x", linestyle=":", alpha=0.5)

    # Bottom-right panel: Predicted spectral-type counts stacked by Confidence Level
    x_cls = np.arange(len(CLASSES))
    bottoms = np.zeros(len(CLASSES), dtype=int)
    for conf_name, conf_color in CONFIDENCE_LEVELS:
        counts = np.array(
            [
                int(((df[st_col] == cls_name) & (df["Confidence Level"] == conf_name)).sum())
                for cls_name in CLASSES
            ]
        )
        ax_dist.bar(x_cls, counts, bottom=bottoms, color=conf_color, width=0.68, label=conf_name, edgecolor="white")
        bottoms += counts

    for idx_c, total_c in enumerate(bottoms):
        if total_c > 0:
            ax_dist.text(idx_c, total_c + 0.12, str(int(total_c)), ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax_dist.set_xticks(x_cls)
    ax_dist.set_xticklabels(CLASSES, rotation=35, ha="right", fontsize=9)
    ax_dist.set_ylabel("Star Count", fontsize=10, fontweight="bold")
    ax_dist.set_ylim(0, max(int(bottoms.max()), 1) + 2.3)
    ax_dist.set_title("Predicted Subtype Counts by Confidence Level", fontsize=11.5, fontweight="bold", pad=8)
    ax_dist.legend(loc="upper right", fontsize=8.2, frameon=True)
    ax_dist.grid(axis="y", linestyle=":", alpha=0.5)

    n_o = int(df[st_col].isin(O_CLASSES).sum())
    n_b = int(df[st_col].isin(B_CLASSES).sum())
    mean_prob = float(df["Probability"].mean())
    summary_text = f"Predicted O: {n_o} | B: {n_b}\nMean Top Prob: {mean_prob:.3f}"
    ax_dist.text(
        0.02,
        0.95,
        summary_text,
        transform=ax_dist.transAxes,
        va="top",
        ha="left",
        fontsize=8.8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f7fafc", edgecolor="#cbd5e0"),
    )

    fig.suptitle(
        f"{dataset_title} — {model_name} Classification Results",
        fontsize=14.5,
        fontweight="bold",
        y=0.97,
    )
    fig.subplots_adjust(left=0.14, right=0.97, top=0.90, bottom=0.09)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def plot_model_comparison(
    bench_df: pd.DataFrame,
    model_dfs: dict[str, pd.DataFrame],
    dataset_title: str,
    out_path: Path,
) -> None:
    """Render a 4-panel comparison across RF, KDE_RF, and PRF for one dataset."""
    fig = plt.figure(figsize=(18, 11), dpi=200)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.15], height_ratios=[1.0, 1.25], wspace=0.22, hspace=0.34)

    ax_dist = fig.add_subplot(gs[0, 0])
    ax_oprob = fig.add_subplot(gs[0, 1])
    ax_mat = fig.add_subplot(gs[1, 0])
    ax_sum = fig.add_subplot(gs[1, 1])

    # Panel A (top-left): Grouped bar chart of predicted spectral-type distribution
    x_cls = np.arange(len(CLASSES))
    width = 0.26
    max_count = 0
    for idx_m, (model_name, _, st_col, m_color) in enumerate(MODELS):
        df = model_dfs[model_name]
        counts = np.array([int((df[st_col] == cls_name).sum()) for cls_name in CLASSES])
        max_count = max(max_count, int(counts.max()))
        offset = (idx_m - 1) * width
        bars = ax_dist.bar(x_cls + offset, counts, width=width, color=m_color, label=model_name, alpha=0.9)
        for b_rect, cnt in zip(bars, counts):
            if cnt > 0:
                ax_dist.text(
                    b_rect.get_x() + b_rect.get_width() / 2,
                    cnt + 0.08,
                    str(cnt),
                    ha="center",
                    va="bottom",
                    fontsize=7.2,
                )

    ax_dist.set_xticks(x_cls)
    ax_dist.set_xticklabels(CLASSES, rotation=35, ha="right", fontsize=9)
    ax_dist.set_ylabel("Star Count", fontsize=10, fontweight="bold")
    ax_dist.set_ylim(0, max_count + 1.5)
    ax_dist.set_title("A. Predicted Spectral-Type Distribution Across Models", fontsize=11.5, fontweight="bold", pad=8)
    ax_dist.legend(loc="upper right", fontsize=9, frameon=True)
    ax_dist.grid(axis="y", linestyle=":", alpha=0.5)

    # Panel B (top-right): Star-by-star Total_O_Prob comparison
    star_ids = list(bench_df["ID"])
    n_stars = len(star_ids)
    x_stars = np.arange(n_stars)
    short_ids = [format_star_label(sid) for sid in star_ids]
    bar_w = 0.26
    for idx_m, (model_name, _, _, m_color) in enumerate(MODELS):
        df = model_dfs[model_name].set_index("ID").loc[star_ids]
        o_vals = df["Total_O_Prob"].to_numpy(dtype=float)
        ax_oprob.bar(x_stars + (idx_m - 1) * bar_w, o_vals, width=bar_w, color=m_color, label=model_name, alpha=0.9)

    ax_oprob.axhline(0.50, color="#e53e3e", linestyle="--", linewidth=1.3, label="0.50 O/B Threshold")
    ax_oprob.set_xticks(x_stars)
    ax_oprob.set_xticklabels(short_ids, rotation=55, ha="right", fontsize=7.8)
    ax_oprob.set_ylabel("Total O Probability", fontsize=10, fontweight="bold")
    ax_oprob.set_ylim(0.0, 1.05)
    ax_oprob.set_title("B. Star-by-Star Total_O_Prob Comparison", fontsize=11.5, fontweight="bold", pad=8)
    ax_oprob.legend(loc="upper right", ncol=2, fontsize=8.3, frameon=True)
    ax_oprob.grid(axis="y", linestyle=":", alpha=0.5)

    # Panel C (bottom-left): Star-by-star predicted spectral-type comparison matrix
    cols = ["Catalog", "RF", "KDE_RF", "PRF"]
    n_cols = len(cols)
    cell_colors = np.zeros((n_stars, n_cols, 3), dtype=float)
    cell_texts = []

    rgb_o = np.array([0.82, 0.90, 0.98])       # light blue
    rgb_b = np.array([0.99, 0.89, 0.80])       # light orange
    rgb_ob = np.array([0.89, 0.91, 0.94])      # neutral gray-blue

    cat_map = dict(zip(bench_df["ID"], bench_df["clean_cat"]))
    pred_maps = {
        m_name: dict(zip(model_dfs[m_name]["ID"], model_dfs[m_name][st_col]))
        for m_name, _, st_col, _ in MODELS
    }

    consensus_count = 0
    for i, sid in enumerate(star_ids):
        cat_lbl = cat_map[sid]
        rf_lbl = pred_maps["RF"][sid]
        kde_lbl = pred_maps["KDE_RF"][sid]
        prf_lbl = pred_maps["PRF"][sid]
        if rf_lbl == kde_lbl == prf_lbl:
            consensus_count += 1

        row_texts = [cat_lbl, rf_lbl, kde_lbl, prf_lbl]
        cell_texts.append(row_texts)

        cat_grp = catalog_coarse_group(cat_lbl)
        cell_colors[i, 0] = rgb_o if cat_grp == "O" else (rgb_b if cat_grp == "B" else rgb_ob)
        for c_idx, pred_lbl in enumerate([rf_lbl, kde_lbl, prf_lbl], start=1):
            cell_colors[i, c_idx] = rgb_o if pred_coarse_group(pred_lbl) == "O" else rgb_b

    ax_mat.imshow(cell_colors, aspect="auto")
    ax_mat.set_xticks(np.arange(n_cols))
    ax_mat.set_xticklabels(cols, fontsize=10, fontweight="bold")
    ax_mat.set_yticks(np.arange(n_stars))
    ax_mat.set_yticklabels(short_ids, fontsize=8.2)
    ax_mat.set_title(
        f"C. Predicted Spectral Class Matrix (Exact 3-Model Consensus: {consensus_count}/{n_stars})",
        fontsize=11.5,
        fontweight="bold",
        pad=8,
    )

    ax_mat.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax_mat.set_yticks(np.arange(-0.5, n_stars, 1), minor=True)
    ax_mat.grid(which="minor", color="white", linestyle="-", linewidth=1.0)
    ax_mat.tick_params(which="minor", bottom=False, left=False)

    for i in range(n_stars):
        agree_3 = cell_texts[i][1] == cell_texts[i][2] == cell_texts[i][3]
        for j in range(n_cols):
            weight = "bold" if (j > 0 and agree_3) else "normal"
            ax_mat.text(j, i, cell_texts[i][j], ha="center", va="center", fontsize=8.2, fontweight=weight, color="#1a202c")

    cat_patches = [
        mpatches.Patch(facecolor=rgb_o, edgecolor="#cbd5e0", label="O-type"),
        mpatches.Patch(facecolor=rgb_b, edgecolor="#cbd5e0", label="B-type"),
        mpatches.Patch(facecolor=rgb_ob, edgecolor="#cbd5e0", label="OB (Catalog)"),
    ]
    ax_mat.legend(handles=cat_patches, loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=3, fontsize=8.5, frameon=True)

    # Panel D (bottom-right): Summary metrics bar chart + exact metrics table
    metric_names = ["O-type %", "B-type %", "Mean Top Prob %", "Catalog O/B Agree %"]
    x_met = np.arange(len(metric_names))
    w_met = 0.25
    summary_lines = []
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
        vals = [o_pct, b_pct, mean_p_pct, agree_pct]
        bars = ax_sum.bar(x_met + (idx_m - 1) * w_met, vals, width=w_met, color=m_color, label=model_name, alpha=0.9)
        for b_rect, v in zip(bars, vals):
            ax_sum.text(
                b_rect.get_x() + b_rect.get_width() / 2,
                v + 1.2,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                fontsize=7.3,
                rotation=0,
            )

        if has_ob:
            unambig_pct = 100.0 * agree_unambig / max(unambig_n, 1)
            summary_lines.append(
                f"{model_name:<6}: O={n_o:2d}, B={n_b:2d}, P={mean_p_pct:4.1f}%, "
                f"Agree={agree_all}/{n_stars} ({unambig_pct:4.1f}% ex-OB)"
            )
        else:
            summary_lines.append(
                f"{model_name:<6}: O={n_o:2d}, B={n_b:2d}, P={mean_p_pct:4.1f}%, "
                f"Agree={agree_all}/{n_stars} ({agree_pct:4.1f}%)"
            )

    ax_sum.set_xticks(x_met)
    ax_sum.set_xticklabels(metric_names, fontsize=9.5, fontweight="bold")
    ax_sum.set_ylabel("Percentage (%)", fontsize=10, fontweight="bold")
    ax_sum.set_ylim(0, 142)
    ax_sum.set_title("D. Model Summary Metrics & Catalog O/B Agreement", fontsize=11.5, fontweight="bold", pad=8)
    ax_sum.legend(loc="upper right", ncol=3, fontsize=8.3, frameon=True)
    ax_sum.grid(axis="y", linestyle=":", alpha=0.5)

    ax_sum.text(
        0.015,
        0.96,
        "\n".join(summary_lines),
        transform=ax_sum.transAxes,
        va="top",
        ha="left",
        family="monospace",
        fontsize=7.3,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f7fafc", edgecolor="#cbd5e0"),
    )

    fig.suptitle(
        f"{dataset_title} — 3-Model Comparison (RF vs. KDE_RF vs. PRF)",
        fontsize=15,
        fontweight="bold",
        y=0.97,
    )
    fig.subplots_adjust(left=0.09, right=0.97, top=0.90, bottom=0.10)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    datasets = [
        {
            "key": "lamost",
            "title": "LAMOST DR10 (19 Stars)",
            "results_dir": Path("results/lamost_stars"),
            "benchmark_csv": Path("lamost_test/lamost_benchmark.csv"),
            "catalog_col": "LAMOST_subclass",
            "comparison_name": "Model_Comparison_lamost.png",
        },
        {
            "key": "sdss",
            "title": "SDSS (20 Stars)",
            "results_dir": Path("results/sdss_20_stars"),
            "benchmark_csv": Path("sdss_test/sdss_20_stars_benchmark.csv"),
            "catalog_col": "SDSS_subclass",
            "comparison_name": "Model_Comparison_sdss.png",
        },
    ]

    for cfg in datasets:
        bench_df, model_dfs = load_dataset(base_dir, cfg)
        out_dir = base_dir / cfg["results_dir"]
        os.makedirs(out_dir, exist_ok=True)

        for model_name, csv_name, st_col, _ in MODELS:
            png_name = csv_name.replace(".csv", ".png")
            out_path = out_dir / png_name
            plot_single_model(model_dfs[model_name], model_name, st_col, cfg["title"], out_path)
            print(f"Saved: {out_path}")

        comp_path = out_dir / cfg["comparison_name"]
        plot_model_comparison(bench_df, model_dfs, cfg["title"], comp_path)
        print(f"Saved: {comp_path}")


if __name__ == "__main__":
    main()
