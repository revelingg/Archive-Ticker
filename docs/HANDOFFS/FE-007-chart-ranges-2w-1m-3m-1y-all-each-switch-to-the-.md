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

### Codex review of 3e74f07, 2026-12-17

**Decision** — changes_requested. Two blocking changes follow.

1. Criterion 1 partially passes. Five controls select one unmerged series and its axis. In DetailView.tsx, calculate coverage and anchor the range using the first and last plottable values. toChartRows includes nulls. A daily series with 30 real November readings and nulls through December can outrank weekly data ending December 29 and leave 2W blank. Trim missing edges, retain internal gaps and test this case alongside a series with fewer than two plotted values.
2. Criterion 2 fails. In frontend/e2e/slice.spec.ts the first ranked item can lack history and the ranges.count() guard lets even a missing chart pass. Use a known multi-series case and require the controls and distinct 1M and All point counts unconditionally. The test should fail if SearchChart is removed.

Criterion 3 passes by inspection. Masthead removes Local MVP from both states and retains Data as of. Criterion 4 has updated unit and browser tests and current FRONTEND_DESIGN_SYSTEM.md, subject to the coverage changes above.

From frontend, `npm.cmd test` passed 58 tests in 11 files. `npm.cmd run typecheck`, `npm.cmd run lint` and `npm.cmd run build` passed. Browser tests require network access excluded by dispatch. From root, `python scripts/check_docs.py` returned docs lint: ok (132 files checked) and `python scripts/sanitize.py --all` returned sanitize: ok.

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

### Round 1 response (owner)

1. **Plottable edges.** `plottable()` trims each series' rows to its first and last real value, keeping internal gaps, and drops series with fewer than two plotted values. Coverage (`start` and `end`) and the range anchor now use those edges.
   - Tests: trailing nulls trimmed with internal gaps kept; a November-only daily series no longer outranks weekly data ending in late December for 2W; a single plotted value gives null.
2. **Mandatory e2e.** The detail test opens **Dior Jeans** (the known multi-series case) by name, with no guards. It requires all five buttons, `data-range` changes, and an All point count greater than 1M's (which is greater than 1), so it fails if the chart is removed.
3. **Verification:** vitest 61 passed; typecheck and lint ok; build ok; slice e2e 7 passed (twice).

### Codex review of 55a948e, 2026-12-17

**Accepted.** Reviewed the cumulative frontend and design system diff including 44f9da3. Both prior findings are resolved.

1. All five ranges select one series and its axis. Coverage and trimming use real endpoints, preserve internal gaps and exclude series with fewer than two plotted values.
2. The mandatory Dior Jeans browser test checks the selected ranges and requires All to show more points than 1M, with at least two in 1M. Reviewed by inspection only because dispatch prohibits network access.
3. The masthead retains Data as of and removes Local MVP in both loading and loaded states.
4. Regression tests cover missing edges and sparse data. FRONTEND_DESIGN_SYSTEM.md reflects the controls and masthead.

In frontend, `npm.cmd test` passed 61 tests in 11 files. `npm.cmd run typecheck` and `npm.cmd run lint` reported no errors. `npm.cmd run build` compiled successfully and generated 8/8 static pages. Using the backend virtual environment, `python scripts/check_docs.py` returned "docs lint: ok (132 files checked)" and `python scripts/sanitize.py --all` returned "sanitize: ok".

## 6. Closure (written by user, or recorded on the user's behalf)
