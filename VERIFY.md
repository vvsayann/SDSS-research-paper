# Deferred-Verification Queue

- **Initialized:** 2026-12-03T14:37+05:00
- **Last updated:** 2026-12-11T02:32+05:00

## Conventions (§2 & §4)

- **Timestamps (§2):** Every queue item and status update uses ISO 8601 with an explicit timezone/offset (for example, `2026-12-03T14:37+05:00`), never a bare date.
- **Status key:** `PENDING` (needs check), `CONFIRMED` (checked and matches), `FAILED` (checked and does not match), `STALE` / `SUPERSEDED` (target change moved on).
- **Link to log IDs:** Reference the originating `BUG-NNN` or `OBS-NNN` ID from `BUGS.md` whenever an item follows from a logged fix or observation.
- **Named closer:** Every `PENDING` entry must name the specific person, environment, external system, or event that can close it.
- **Lighter checks first:** Note which light checks were already run (for example, syntax checks or source-level greps) alongside the heavier check being deferred.
- **Triage rule:** Any `PENDING` entry untouched for 2 sessions must be surfaced under **Triage — Needs Attention** at the top of this file.
- **Batching:** Log entries per coherent unit of work rather than after every small edit.

## Triage — Needs Attention

None (queue is empty).

## Queue Index

| Ref ID | Summary | Closer | Status | Updated |
| :--- | :--- | :--- | :--- | :--- |
| `spectral-classifier-figures` | Visual check of all 8 regenerated PNG/PDF figure pairs across LAMOST and SDSS | User | `PENDING` | 2026-12-10T21:54+05:00 |
| `spectral-classifier-architecture-pdf` | Visual review of 5-page `scripts/pdf/code_architecture.pdf` in user's PDF viewer | User | `PENDING` | 2026-12-10T22:31+05:00 |
| `bossnet-figures` | Visual check of BOSSNet PNG/PDF summary and comparison figure pairs | User | `PENDING` | 2026-12-11T02:32+05:00 |

## Entries

### VERIFY — spectral-classifier-figures
- **Logged:** 2026-12-10T21:54+05:00
- **Status:** PENDING
- **Closer:** User (visual inspection of all 8 PNG and PDF pairs in `Mohsin_Tahir/experiments/SpectralClassifier/results/`)
- **Light checks already run:** Executed `.\.venv\Scripts\python.exe Mohsin_Tahir\experiments\SpectralClassifier\scripts\plot_results.py` (exit 0), confirmed all 26 generated outputs exist with non-zero size and expected CSV row counts (`19`, `20`, `3`), confirmed zero `git diff` on upstream `Classification_Results_{RF,KDE_RF,PRF}.csv`, and visually inspected `results/lamost_stars/Classification_Results_RF.png` and `results/sdss_20_stars/Model_Comparison_sdss.png`.
- **What changed:** Refactored `plot_results.py` with centralized `plot_style.py` and loud input validation to emit §6-compliant figure triples (provenance-annotated CSV, 200 DPI PNG, and vector PDF) with bottom provenance footers.
- **What to check:** Open all 8 regenerated `.png` and `.pdf` files in `results/lamost_stars/` and `results/sdss_20_stars/` to confirm vector PDF text rendering, font legibility, and zero layout clipping or footer overlap across the remaining 6 figures not inspected directly.
- **Why:** A failed check would indicate layout clipping, unreadable PDF font substitution, or overlapping footers on one of the uninspected figures before paper inclusion.

### VERIFY — spectral-classifier-architecture-pdf
- **Logged:** 2026-12-10T22:31+05:00
- **Status:** PENDING
- **Closer:** User (visual review of `Mohsin_Tahir/experiments/SpectralClassifier/scripts/pdf/code_architecture.pdf` in PDF viewer)
- **Light checks already run:** Executed `.\.venv\Scripts\python.exe Mohsin_Tahir\experiments\SpectralClassifier\scripts\generate_architecture_pdf.py` (exit `0`), verified `%PDF-` header, `122037` bytes, and `5` pages, and inspected all 5 rendered pages via `read_file`.
- **What changed:** Added `generate_architecture_pdf.py` and generated the 5-page architecture PDF inside `Mohsin_Tahir/experiments/SpectralClassifier/scripts/pdf/code_architecture.pdf`.
- **What to check:** Open `code_architecture.pdf` in a local PDF viewer and confirm readable font rendering, table alignment, and architecture accuracy across Pages 1–5.
- **Why:** A failed check would indicate platform-specific PDF font issues or stale architectural details before sharing with collaborators.

### VERIFY — bossnet-figures
- **Logged:** 2026-12-11T02:32+05:00
- **Status:** PENDING
- **Closer:** User (visual review of `bossnet_sdss_summary.{png,pdf}` and `bossnet_lamost_comparison.{png,pdf}` in `Mohsin_Tahir/experiments/BOSSNet/results/`)
- **Light checks already run:** Executed `.\.venv\Scripts\python.exe Mohsin_Tahir\experiments\BOSSNet\plot_bossnet_results.py` (exit `0`), verified non-empty CSV/PNG/PDF/Markdown outputs (`60` SDSS rows, `20` LAMOST rows), and visually inspected both rendered PNGs via `read_file`.
- **What changed:** Added `Mohsin_Tahir/experiments/BOSSNet/plot_bossnet_results.py` reusing `plot_style.py` constants and generated `bossnet_sdss_summary.{csv,png,pdf}`, `bossnet_lamost_comparison.{csv,png,pdf}`, and `bossnet_summary.md`.
- **What to check:** Open both `.pdf` files in a local PDF viewer to confirm vector text rendering and layout fidelity alongside the inspected `.png` files.
- **Why:** A failed check would indicate PDF-specific font substitution or layout clipping before paper inclusion.

Use the template below when queueing a verification check:

```markdown
### VERIFY — <Ref ID, e.g. BUG-001 or unit/scope>
- **Logged:** YYYY-MM-DDTHH:MM+05:00
- **Status:** PENDING
- **Closer:** Who or what resolves this check (e.g., user in PyCharm, next full model run).
- **Light checks already run:** Specific checks already verified locally.
- **What changed:** One-line summary of the change.
- **What to check:** Exact, unambiguous steps or output to inspect.
- **Why:** What a failed check would mean.
```
