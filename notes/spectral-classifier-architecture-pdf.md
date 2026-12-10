# SpectralClassifier Architecture PDF Notes

- **Created:** 2026-12-10T22:31+05:00
- **Scope:** `Mohsin_Tahir/experiments/SpectralClassifier/scripts/generate_architecture_pdf.py` and `Mohsin_Tahir/experiments/SpectralClassifier/scripts/pdf/code_architecture.pdf`.

## What It Does and Why

`generate_architecture_pdf.py` builds a 5-page Portrait Letter PDF at `Mohsin_Tahir/experiments/SpectralClassifier/scripts/pdf/code_architecture.pdf` documenting the complete `SpectralClassifier` codebase architecture.
The document covers the end-to-end 4-stage pipeline, SDSS/LAMOST FITS ingestion and 17-line EW math, RF/KDE-RF/PRF compatibility shims, `plot_style.py` and `plot_results.py` validation and §6 figure-triple outputs, and CLI workflows and schemas.
Generating the PDF programmatically from Python with `matplotlib.backends.backend_pdf.PdfPages` and importing shared palette constants from `plot_style.py` keeps styling centralized and avoids adding external PDF dependencies to `.venv`.

## Judgment Calls & Rejected Alternatives

- **Script-generated `PdfPages` over external libraries or static hand-written docs:** Using `matplotlib`'s built-in `PdfPages` required no new packages in `.venv` (`reportlab`, `fpdf`, and `weasyprint` are not installed) and keeps the PDF deterministically reproducible.
- **5-page structured breakdown:** Splitting the pipeline, Stage 1 EW math + 17-line table, Stage 2 shims, Stage 4 validation + inventory, and CLI/schema contracts across five pages avoided cramped typography and kept all diagrams and tables legible.

## Validation

- **Verified:** Executing `.\.venv\Scripts\python.exe Mohsin_Tahir\experiments\SpectralClassifier\scripts\generate_architecture_pdf.py` exited with code `0` and produced `code_architecture.pdf` (`122037` bytes, `%PDF-` header, `5` pages).
- **Verified (visual):** Inspecting all five rendered pages of `code_architecture.pdf` via `read_file` after layout adjustments confirmed zero text clipping, zero card/arrow overlap, and clean headers and footers.
- **Deferred:** Human visual sign-off of `code_architecture.pdf` in the user's PDF viewer is queued in `VERIFY.md` (`spectral-classifier-architecture-pdf`).

## Known Limitations

- Running the script inside the sandbox logs the same non-fatal `Permission denied` warning on `C:\Users\zbook\.matplotlib\fontlist-v3.11.0.json.matplotlib-lock` without affecting the saved PDF.
- The architecture text and `LINE_SPECS_TABLE` inside `generate_architecture_pdf.py` must be updated manually if future edits change the pipeline stages, schemas, or `LINE_SPECS`.
