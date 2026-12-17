# FE-005: D-016 board iteration: what's trending and why; hide provenance; plain-language summary; colour

Task card: [docs/AGENT_QUEUE/FE-005.md](../AGENT_QUEUE/FE-005.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome:** the owner's M5 walkthrough notes, recorded as D-016, are the spec. The app answers *what is trending now, and why*, like a stock board. Provenance is never shown to users. Up and down are coloured. Names link to the detail page. The signal and evidence tables are replaced by a plain-language summary. Search history is one Google Trends chart with a range filter. The Sources page is removed.
- **Exclusions:** the visual redesign, which will follow from examples the owner provides; backend changes, where the scoring gaps go to BE-011; LLM search expansion (M6, blocked on the AI provider decision O5).
- **Acceptance:**
  1. The Board ranks every scored item; names link to the detail page; there are no "Read dossier" buttons.
  2. No provider, API or metric names appear anywhere (e2e checks the page text); `/sources` returns 404 and leaves the nav.
  3. Up is green and down is red, always with ▲/▼ and a sign.
  4. The detail page has a "Why it's trending" summary built only from collected data, a search chart with 1M/3M/1Y/All, related entities, and no 7/30/90 tabs.
  5. The FE-004 state handling holds: missing values never render as 0; stale data shows its age; errors have view-preserving retry; the backend-down case is covered.
- **Branch:** `claude/FE-005-board-iteration`, stacked on FE-004.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Delivered:**
  - **Board** (`/`): biggest movers, the "what's moving now" groups only when non-empty, and all tracked items ranked by `rankBoard`.
  - **Index:** the same board with type, trend and confidence filters; momentum and confidence sort.
  - **Detail page:**
    - header with the 2-week change (large, coloured), the trend in words, momentum with a bar, confidence in words, and data age;
    - "Why it's trending" (`buildSummary` in `src/lib/words.ts`): search change and seasonal context, the latest scan's post and video counts, recurring hashtags from collected posts, what isn't counted yet, and an early-signal caveat. It never invents a direction: insufficient data says so and gives the real history start;
    - search history: an area chart on the Google Trends index with 1M/3M/1Y/All. It uses the series with the most recent real values; an empty refresh never wins. Full history is requested explicitly, because the endpoint's default window is recent only;
    - related entities.
  - **Ticker band:** real two-week movers from `GET /trends`.
  - **Colours:** `--up` and `--down` tokens.
- **Removed:**
  - `/sources`;
  - SourceTable, Evidence/MethodNote, the signal chart, FamilySignals, SignalsSection, TrendTable;
  - the trend helpers and tests that nothing used any more.
- **Verification:**
  - typecheck and lint ok; vitest 40 passed (words, format, trends, Board, States, catalog); build ok (8 routes);
  - e2e: 10 passed in each of 3 runs. That includes the D-016 checks (no provider text on the Board, Index or Detail, and `/sources` is 404), the range buttons, URL sort and filter, not-found, keyboard, and the backend-down case with a cursor-preserving retry;
  - screenshots of the Board, Dior Jeans (summary and chart) and Saint Laurent (insufficient data, with the correct 2025 history start and the full chart).
- **Docs:** D-016 in DECISIONS.md; FRONTEND_DESIGN_SYSTEM §4–§6 rewritten; the CLAUDE.md frontend convention updated; READMEs and ROADMAP updated.
- **Seen, not changed here (BE-011):** Saint Laurent scores `insufficient_data` despite 15 months of weekly Trends data, because the scorer needs daily coverage. Stitched Trends values exceed 100 (up to 168).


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
