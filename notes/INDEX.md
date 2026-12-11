# Per-Unit Documentation Index

- **Initialized:** 2026-12-03T14:37+05:00
- **Last updated:** 2026-12-10T22:31+05:00

## Conventions (§7)

- **Filenames:** Store per-unit notes in `notes/` using lowercase or kebab-case names (for example, `notes/snr-pipeline.md`).
- **Write as work happens:** Each non-trivial module, experiment, or feature area carries a short note covering what it does and why, judgment calls (with explicit attribution and rejected alternatives), what was validated, and known limitations.
- **Forked experiments:** Report the outcome of any forked experiment back to its parent unit note or `HANDOFF.md`.
- **Living index:** Add a row here in the same change that creates a unit note, and sweep status changes here in the same change.
- **Superseded notes:** Never delete a note when a unit is removed or absorbed; add a `Superseded by <X>` header at the top of that note instead.

## Unit Notes Index

| Note | Unit / Scope | Status | Summary |
| :--- | :--- | :--- | :--- |
| [spectral-classifier-figures.md](file:///c:/Users/zbook/PycharmProjects/SDSS-research-paper/notes/spectral-classifier-figures.md) | `Mohsin_Tahir/experiments/SpectralClassifier/scripts/plot_results.py` & `plot_style.py` | Active | Documents §6 figure-triple generation (CSV, PNG, PDF), centralized styling, and input validation. |
| [spectral-classifier-architecture-pdf.md](file:///c:/Users/zbook/PycharmProjects/SDSS-research-paper/notes/spectral-classifier-architecture-pdf.md) | `Mohsin_Tahir/experiments/SpectralClassifier/scripts/generate_architecture_pdf.py` & `pdf/code_architecture.pdf` | Active | Documents the 5-page SpectralClassifier code architecture PDF generator and visual layout verification. |

## What's Still Open

- Visual inspection of all 8 PNG/PDF pairs queued in `VERIFY.md` (`spectral-classifier-figures`).
- Visual review of the 5-page architecture PDF queued in `VERIFY.md` (`spectral-classifier-architecture-pdf`).
