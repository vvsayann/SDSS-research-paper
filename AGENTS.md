# Project Agent Instructions

Derived from `WORKING_CONVENTIONS.md`; §1–17 adopted, with `PLAN.md` (§1) kept conditional for major multi-phase overhauls only.

## Working Boundary & Timestamp Format

- **Working boundary (§9):** `c:\Users\zbook\PycharmProjects\SDSS-research-paper`.
- Every read, edit, write, search, and command must stay rooted inside this directory.
- **Timestamp format (§2):** Use ISO 8601 with an explicit timezone/offset across every working document and dated note (for example, `2026-12-03T14:36+05:00` or UTC `2026-12-03T09:36Z`).
- Never use a bare date or local time without an offset.

## Adopted Conventions (§1–17)

- **Working documents (§1, §3, §4, §7):** Keep `HANDOFF.md`, `BUGS.md`, `VERIFY.md`, and per-unit notes under `notes/` (`notes/INDEX.md`).
- Keep `PLAN.md` conditional for major multi-phase overhauls with distinct sequential phases.
- Use `SCREAMING_CASE.md` for root working docs, lowercase or kebab-case filenames under `notes/`, and `.generated.md` for auto-generated indexes.
- **Verify, don't assume (§5) & Claim vocabulary (§16):** Replace assumptions with concrete, reproducible checks and state what result would falsify an assumption before running a check.
- Label non-trivial claims about state as `verified`, `inferred`, `assumed`, or `unknown`.
- **Generated artifacts (§6):** Never hand-retype computed values or tables into Markdown, LaTeX, or docs; generate tables directly from data files by script.
- Keep style/format constants in one place, fail loudly on stale or un-derivable inputs, and generate figure triples (source CSV, preview PNG, and vector PDF/SVG) from the same script run.
- **Frozen vs. living documents (§8):** Never rewrite frozen pre-commitments, specs, or snapshots in place; append a timestamped `## Addendum <ISO-8601> — <reason>` section instead.
- Update living documents in place across every file where a shared fact appears in the same change, and report exceptions per-case rather than averaging them away.
- **Scope, subagents & destructive actions (§9, §10):** Do not spawn subagents by default for serial work; when spawned, restate the working boundary explicitly and verify their actual outputs and diffs.
- Confirm with the user before any destructive or irreversible operation (`rm` outside the tree, `rm -rf`, wholesale file overwrites, shared history rewrites, out-of-scope edits, mass refactors, or external deletions).
- **Git discipline (§11):** Never commit unless explicitly asked, and treat any authorization as single-instance rather than standing.
- Never commit secrets or credentials, check `git status` after staging, amend only unpushed commits, and reference log IDs (`BUG-NNN` / `OBS-NNN`) in relevant commit messages.
- **Code style (§12), Prose formatting (§13) & Determinism (§14):** Match the project's existing style and dependency-pinning discipline, and avoid speculative error handling.
- In prose files, write one sentence per line (exempting tables and code blocks) and keep descriptive notes separate from interpretive conclusions.
- When work involves randomness, derive per-run seeds deterministically from a single named master seed and thread one generator object through downstream calls.
- **Session-end, resume & regular checkpoints (§15, §17):** When `HANDOFF.md` exists, read it first and complete the §15 resume checklist (re-derive the active environment, inspect `git log` since the handoff timestamp, check changed `BUGS.md` entries and `PENDING` `VERIFY.md` items, and check `PLAN.md` if present) before touching code or other files.
- Log findings and fixes in `BUGS.md`, `VERIFY.md`, and `notes/` as they happen, and run the §15 sweep at major coherent checkpoints as well as at session end, leaving the working-tree state explicitly named in `HANDOFF.md`.

## Precedence & Task Scope

- If a user instruction in the current session contradicts `WORKING_CONVENTIONS.md`, follow the user's instruction immediately.
- Do not modify project code, scripts, data, or git history except as requested for the active task.
