"""Shared style, layout, threshold, and numeric-formatting constants for SpectralClassifier plots."""

from __future__ import annotations

RASTER_FORMAT = "png"
VECTOR_FORMAT = "pdf"
RASTER_DPI = 200

SINGLE_MODEL_FIGSIZE = (18, 10)
COMPARISON_FIGSIZE = (18, 11)

O_COLOR = "#2b6cb0"
B_COLOR = "#dd6b20"
OB_COLOR = "#718096"
HIGHLIGHT_EDGE_COLOR = "#e53e3e"
TEXT_DARK = "#1a202c"
TEXT_LIGHT = "white"
GRID_COLOR = "white"
BOX_FACE_COLOR = "#f7fafc"
BOX_EDGE_COLOR = "#cbd5e0"
HEATMAP_CMAP = "YlGnBu"

MATRIX_CELL_RGB: dict[str, tuple[float, float, float]] = {
    "O": (0.82, 0.90, 0.98),
    "B": (0.99, 0.89, 0.80),
    "OB": (0.89, 0.91, 0.94),
}

MODEL_COLORS: dict[str, str] = {
    "RF": "#1f77b4",
    "KDE_RF": "#2ca02c",
    "PRF": "#9467bd",
}

CONFIDENCE_LEVELS: list[tuple[str, str]] = [
    ("Strong Candidate", "#1a7f37"),
    ("Good Candidate", "#2b6cb0"),
    ("Candidate", "#a0aec0"),
]

FONT_SIZES: dict[str, float] = {
    "suptitle": 14.5,
    "suptitle_comparison": 15.0,
    "panel_title": 11.5,
    "heatmap_title": 12.0,
    "axis_label": 10.0,
    "heatmap_axis_label": 10.5,
    "tick_major": 9.5,
    "tick_minor": 9.0,
    "tick_star_hm": 8.8,
    "tick_star_ob": 7.6,
    "tick_star_comp": 7.8,
    "tick_star_mat": 8.2,
    "legend": 8.5,
    "legend_comp": 9.0,
    "legend_small": 8.2,
    "legend_oprob": 8.3,
    "cell_text": 7.8,
    "cell_text_mat": 8.2,
    "bar_label": 8.5,
    "bar_label_small": 7.2,
    "bar_label_pct": 7.3,
    "summary_box": 8.8,
    "summary_box_mono": 7.3,
    "footer": 8.0,
}

OB_PROB_THRESHOLD = 0.50
HEATMAP_ANNOT_MIN = 0.05
HEATMAP_DARK_TEXT_CUTOFF = 0.52
PROB_SUM_TOLERANCE = 1e-2

PROB_DECIMALS = 2
MEAN_PROB_DECIMALS = 3
PCT_DECIMALS = 1

BAR_ALPHA = 0.9
GRID_ALPHA = 0.5
HIGHLIGHT_LINEWIDTH = 2.0
THRESHOLD_LINEWIDTH = 1.2
THRESHOLD_COMP_LINEWIDTH = 1.3

SINGLE_SUBPLOTS_ADJUST = {"left": 0.14, "right": 0.97, "top": 0.90, "bottom": 0.11}
COMP_SUBPLOTS_ADJUST = {"left": 0.09, "right": 0.97, "top": 0.90, "bottom": 0.12}
FOOTER_Y = 0.012


def fmt_prob(val: float) -> str:
    """Format a per-class probability using the shared precision constant."""
    return f"{float(val):.{PROB_DECIMALS}f}"


def fmt_mean_prob(val: float) -> str:
    """Format a summary mean probability using the shared precision constant."""
    return f"{float(val):.{MEAN_PROB_DECIMALS}f}"


def fmt_pct(val: float) -> str:
    """Format a percentage value using the shared precision constant."""
    return f"{float(val):.{PCT_DECIMALS}f}%"
