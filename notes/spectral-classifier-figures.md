# SpectralClassifier Figure Generation Notes

- **Created:** 2026-12-10T21:54+05:00
- **Scope:** `Mohsin_Tahir/experiments/SpectralClassifier/scripts/plot_style.py`, `Mohsin_Tahir/experiments/SpectralClassifier/scripts/plot_results.py`, and figure outputs under `Mohsin_Tahir/experiments/SpectralClassifier/results/`.

## What It Does and Why

`plot_results.py` renders six per-model classification figures (`RF`, `KDE_RF`, `PRF` across LAMOST DR10 and SDSS) and two 3-model comparison figures (`Model_Comparison_lamost` and `Model_Comparison_sdss`).
To satisfy `WORKING_CONVENTIONS.md` §6, every rendered figure now emits a synchronized figure triple—source CSV data, raster PNG preview (`200` DPI), and vector PDF—from the same `matplotlib` figure object and script run.
Shared palette, layout, threshold, and numeric-precision constants live in `plot_style.py` so formatting and visual styles cannot drift across panels.

## Judgment Calls & Rejected Alternatives

- **Separate `*_plot_data.csv` alongside upstream classifier CSVs:** Single-model runs emit `Classification_Results_<MODEL>_plot_data.csv` instead of overwriting `Classification_Results_<MODEL>.csv`, preserving the raw classifier output untouched while giving each figure a self-contained provenance-annotated CSV.
- **Comparison summary table in a companion CSV:** `Model_Comparison_<key>.csv` stores the per-star comparison matrix and O-probabilities while `Model_Comparison_<key>_summary.csv` stores Panel D's exact model summary metrics so every plotted number is machine-readable without parsing header comments.
- **Separate PNG and PDF metadata dictionaries:** `matplotlib`'s PDF backend rejects non-standard metadata keys, so `save_figure_triple` passes standard PDF keys (`Title`, `Subject`, `Creator`, `Keywords`) to `.pdf` and PNG text keys (`Title`, `Software`, `Source`, `Creation Time`) to `.png`.
- **Root `SNR_value_plot.py` left untouched:** `SNR_value_plot.py` only opens an interactive `plt.show()` window and saves no figure files on disk, so it was kept out of scope for this change.

## Validation

- **Verified:** Running `.venv\Scripts\python.exe Mohsin_Tahir\experiments\SpectralClassifier\scripts\plot_results.py` exited with code `0` and produced 26 non-empty output files across `results/lamost_stars/` and `results/sdss_20_stars/` (`8` PNGs, `8` PDFs, `6` `*_plot_data.csv`, `2` `Model_Comparison_*.csv`, and `2` `Model_Comparison_*_summary.csv`).
- **Verified:** `git diff` confirmed that all six upstream `Classification_Results_{RF,KDE_RF,PRF}.csv` files remained unmodified.
- **Verified:** Every generated CSV begins with `# AUTO-GENERATED — DO NOT HAND-EDIT` and parses cleanly with `pd.read_csv(..., comment="#")` at expected row counts (`19` for LAMOST, `20` for SDSS, and `3` for each summary CSV).
- **Verified (visual sample):** Inspecting `Classification_Results_RF.png` (LAMOST) and `Model_Comparison_sdss.png` (SDSS) showed no overlap between provenance footers, legends, or axis labels.
- **Deferred:** Human visual review of all eight PNG and PDF pairs is queued in `VERIFY.md`.

## Known Limitations

- Running `plot_results.py` in a sandboxed environment logs a non-fatal `Permission denied` warning when `matplotlib` tries to write its global font cache lock under `C:\Users\zbook\.matplotlib`, without affecting figure output.
- Generated CSV files are currently written with CRLF line endings on Windows unless normalized by git, while `lineterminator="\n"` keeps row spacing compact without blank rows.
