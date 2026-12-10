# Bug & Observation Log

- **Initialized:** 2026-12-03T14:37+05:00
- **Last updated:** 2026-12-03T14:37+05:00

## Conventions (§2 & §3)

- **Timestamps (§2):** Every logged event carries an ISO 8601 timestamp with explicit timezone/offset (for example, `2026-12-03T14:37+05:00`), never a bare date.
- **Status key:** `OPEN` (needs decision or fix), `FIXED` (changed in working tree, not yet confirmed), `VERIFIED` (directly tested against code/repo and confirmed correct), `CLOSED` (superseded or deliberate no-action; state reason inline in the index), `DEFERRED` (tracked for later).
- **Prefixes (origin, not severity):** `BUG-` for a defect in code or data, and `OBS-` for a design tradeoff, judgment question, or deliberate choice worth recording.
- **Project-global IDs:** Assign IDs sequentially (`BUG-001`, `OBS-001`) in discovery order and never reuse or renumber them.
- **Order & updates:** Append the newest entry at the bottom, and update the index row in the same change as any entry status change.
- **Cross-referencing:** When a `FIXED` item needs human or expensive confirmation, cross-reference its ID bidirectionally with `VERIFY.md`.
- **Entry structure for fixed items:** Put the resolution first (what was true and what changed), preserve the original diagnosis underneath labeled as such, and record affected files and downstream impact.
- **Wrong fixes:** Revert and mark a wrong fix explicitly with a pointer to the entry holding the correct diagnosis rather than deleting it.

## Index

No issues or observations are logged yet; the next available IDs are `BUG-001` and `OBS-001`.

| ID | Description | Status | Updated |
| :--- | :--- | :--- | :--- |

## Entries

Use the template below when adding a new entry at the bottom of this section:

```markdown
### BUG-001 — Short title
- **Logged:** YYYY-MM-DDTHH:MM+05:00
- **Status:** OPEN
- **Verify ref:** (optional link to VERIFY.md when FIXED)
- **Impact:** Affected scripts, data, or downstream artifacts.
- **Resolution:** (fill in above Original Diagnosis once FIXED or CLOSED; never delete Original Diagnosis)
- **Original Diagnosis:** What was observed and why it appeared to happen.
```
