# FE-007: Chart ranges 2W/1M/3M/1Y/All each switch to the series covering them; drop 'Local MVP' from the masthead

Task card: [docs/AGENT_QUEUE/FE-007.md](../AGENT_QUEUE/FE-007.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome (owner, 2026-12-17):**
  - Search history offers 2W, 1M, 3M, 1Y and All, and the chart view actually switches when a button is pressed. Before, the newest daily series (one month) was drawn for every range.
  - "Local MVP" leaves the masthead; "Data as of" stays.
- **Acceptance:**
  1. Five range buttons; each draws the series covering it (daily for short ranges, weekly history for long ones), and series are never merged.
  2. The e2e proves the view changes between 1M and All.
  3. No "Local MVP" text; "Data as of" is visible.
  4. Tests and docs updated.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Range selection:**
  - `pickForRange()` in `words.ts`, which `RANGES` now uses with 2W added.
  - `SearchChart` takes every chartable search series (`options`) and picks one per range; axis and caption follow the chosen series. The DetailView builds the options.
  - A note under the chart says levels can't be compared across ranges, since Google scales each period to its own peak.
- **Masthead:** the "Local MVP" text is removed.
- **Tests:** unit tests for 2W and 1M → daily, 3M, 1Y and All → weekly, the fallback and an empty list; the e2e asserts five buttons, `data-range` changes and a different point count between 1M and All, plus no "Local MVP".
- **Verification:**
  - vitest 58 passed; typecheck and lint ok; build ok; slice e2e 7 passed (twice).
  - The catalog e2e wasn't run: it would recreate the E2E entities deleted today at the owner's request. A cleanup follow-up is noted.
  - Screenshots: Dior Jeans at 1M (daily, 16 November to 15 December) and at 1Y (weekly, showing the April 2026 spike).
- **Owner-approved cleanup today:** 29 E2E test entities, 58 test keywords and 81 test scores deleted from the local DB in one asserted transaction. All 105 seeds are intact.


- **Summary:**
- **Files created / modified / deleted:**
- **Diff (or how to view it):**
- **Commands actually run and their results:**
- **Tests not run and why:**
- **Mocked / incomplete / unverified behavior:**
- **Deviations from the approved plan:**
- **Follow-up work:**
- **Docs updated (or 'none needed: <reason>'), and `scripts/check_docs.py` result:**
- **`scripts/sanitize.py --all` result, and any `sanitize: allow` markers added (with reasons):**

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
