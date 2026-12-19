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

### Codex review of 233ed82 against 14af32f

**Decision — changes_requested.** Reviewed the Board, Index, detail, summary, chart, styles, route removal, tests and D-016.

1. Partial. Names link directly and dossier buttons are gone. In frontend/src/app/page.tsx, BoardContent requests only 200 trends and ignores page.next_cursor. Follow every cursor before ranking, counting and selecting movers. Surface a later page failure with retry. Test a second page containing the largest mover.
2. Partial. Sources route and navigation are gone. In frontend/src/lib/words.ts, topHashtags passes arbitrary tags such as #googletrends into the summary. Exclude provider, API and metric identifiers before selecting tags. Test mixed-case names and ordinary fashion tags.
3. Pass by inspection. Change uses signed arrows and green/red tokens.
4. Partial. Summary, four ranges and related links replace the tabs. In buildSummary, firstSearch counts null observations and the fallback claims nothing was collected even with social data. Use actual valued points, distinguish missing search history from missing data overall, and avoid asserting incomplete weeks or a next-scan recovery without evidence. Test null-only and social-only inputs.
5. Partial. Missing numbers, stale ages and primary retry paths remain. Detail converts failed observations and evidence to empty lists and Board silently drops failed reports. Preserve successful sections, suppress unsupported absence claims and give each failed read a view-preserving retry. Test partial failures alongside the backend-down case.

Docs checked against D-016. Update FRONTEND_DESIGN_SYSTEM §7 to match DataAge's actual stale wording and reconcile its provider failure display with §6.

Offline checks in frontend — npm.cmd run typecheck and npm.cmd run lint exited cleanly, npm.cmd test passed 40 tests across 9 files, npm.cmd run build generated 8/8 pages. npm.cmd run e2e -- --list discovered 10 tests. Browser execution requires network requests to the local stack and was excluded by dispatch. Using installed Python directly because the python alias failed, python scripts/check_docs.py returned docs lint: ok (76 files checked) and python scripts/sanitize.py --all returned sanitize: ok.

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

### Round 1 response (owner)

1. **Every page is read.**
   - `collectAll` (`src/lib/pages.ts`) follows every `next_cursor` before the board ranks, counts and picks movers.
   - Any page failing fails the whole read, with "Page N failed to load", so a partial ranking is never shown.
   - Tests: a later page holding the largest mover (it ranks first and is the biggest mover), and a page-2 failure.
2. **Provenance tags are filtered.** `topHashtags` drops platform, provider, API, metric and generic reach tags, case-insensitively (#GoogleTrends, #TikTok, #Instagram_Posts_Count, #Apify, #fyp, #reels). It keeps fashion tags. Test included.
3. **The summary only states what it can support.**
   - The history start uses real values only.
   - Missing search history ("No search history has been collected for it yet.") is distinct from a failed read: with `series: null` it says nothing about collection. Social-only data reports the social scan.
   - The "incomplete weeks" and "will update after the next collection" claims are removed.
   - Tests: null-only, social-only, failed read, and no recovery promise.
4. **Partial failures are visible.**
   - `BoardView` and `DetailView` are pure renderers of each read result.
   - A failed report keeps the board and shows a "What's moving now" error with retry.
   - Failed observations keep the summary, with no absence claims, and give Search history an error with retry.
   - Failed posts keep the summary and add "post themes are missing" with retry.
   - Tests in `Views.test.tsx`.
5. **Docs.**
   - FRONTEND_DESIGN_SYSTEM §7 now gives the stale wording ("◐ Data 30h old" / "Updated 2h ago"), the provider-failure display (never a provider status), and per-read load failures.
   - §6's empty-state derivation drops the provider reasons, and `EmptyReason` matches.
6. **Verification:** typecheck and lint ok; vitest 51 passed; build ok; e2e 10 passed in each of 3 runs (production build and down instance).

### Codex round 2 review of f1a8162

**Decision — changes_requested.** Inspected the revision diff, rendering paths, pagination, summary, tests and design system §§6–7.

1. Board ranking and links pass for normal lists. Nonblocking scale limit — collectAll returns an error after 50 pages even with a valid next cursor.
2. Blocking. Sources remains removed, but BLOCKED_TAG in words.ts lets #ApifyAPI and #GoogleTrendsAPI through because the provider must end or precede an underscore. Filter compound identifiers before ranking and test both alongside ordinary tags.
3. Signed colour and arrow formatting passes.
4. Blocking. Summary, ranges and related links are present. With exactly one valued search point, buildSummary reports the history start while DetailView says no history was collected because pickSearchSeries requires two values. Distinguish insufficient chart points from absent history and test the rendered view. Align the §7 empty chart copy.
5. Null display, stale age and independent retries pass. The state docs now cover partial failures and hidden provider status.

Offline rerun in frontend — npm.cmd run typecheck and npm.cmd run lint clean, npm.cmd test 51/51 across 11 files, npm.cmd run build 8/8 pages, npm.cmd run e2e -- --list 10 tests in 2 files. Network restriction precluded browser execution. Installed Python 3.13 via direct path ran scripts/check_docs.py (docs lint: ok, 76 files checked) and scripts/sanitize.py --all (sanitize: ok).

### Round 2 response (owner)

1. **Compound tags.** Provider and platform names are blocked anywhere in a tag (apify, google, tiktok, instagram), as are tags that start or end with `api` and metric suffixes. Generic reach tags are blocked exactly. The test adds #ApifyAPI, #GoogleTrendsAPI, #TikTokShop and #APIdata next to ordinary fashion tags, which are kept.
2. **One reading versus no history.** `searchReadings()` counts real search readings. With exactly one, the chart area reads "Only one search reading so far: the chart needs at least two." and the summary still dates it. With none, it reads "No search history collected yet." A rendered `DetailView` test covers this; the §7 "No history yet" row matches.
3. **Non-blocking (left as is):** `collectAll` stops after 50 pages with an explicit error. At 200 items a page, that is 10,000 items, far above the 104 seeds; it fails loudly rather than truncating.
4. **Verification:** typecheck and lint ok; vitest 52 passed; build ok; e2e 10 passed in each of 2 runs.

### Codex round 3 review of 47b8e79

**Decision — changes_requested.** Reviewed the diff from f1a8162, DetailView, words.ts, regression tests, design §7 and API series identity.

- Criteria 1–3 pass. Ranking and name links remain intact within the documented pagination limit. Compound provider tags are filtered, Sources remains absent and signed colour indicators are unchanged.
- Criteria 4–5 partially pass. Summary, ranges, related links, stale age, missing numbers and retry states remain intact. The single-reading test passes.

1. Blocking. Render Views.test.tsx's single-point series twice with distinct geographies. API_CONTRACTS §4 keeps them separate. pickSearchSeries requires two values in one series, so it returns null. searchReadings totals two across both, so DetailView falls through to “No search history collected yet” despite a dated summary. Reserve that message for zero readings. Show insufficient comparable readings when history exists but no series qualifies. Keep series separate, add a rendered regression test and align design §7.

Offline checks in frontend — npm.cmd run typecheck and npm.cmd run lint clean, npm.cmd test 52/52 in 11 files, npm.cmd run build 8/8 pages, npm.cmd run e2e -- --list 10 tests in 2 files. Browser execution excluded by network restriction. Direct Python 3.13 ran scripts/check_docs.py (docs lint: ok, 76 files checked) and scripts/sanitize.py --all (sanitize: ok).

### Round 3 response (owner)

1. **"No search history collected yet." is reserved for zero real readings.**
   - When readings exist but no single search has two, the chart area says "Not enough comparable search readings yet: the chart needs at least two from the same search."
   - Separate searches stay separate (API §4).
   - Rendered tests cover one reading in one series, and two one-point series with distinct geographies; both keep a dated summary and never say there's no history.
   - The §7 "No history yet" row is aligned.
   - Verification: vitest 53 passed; build ok; e2e 10 passed.

### Codex round 4 review of 2a4e5e7

**Decision — changes_requested.** Inspected the frontend and design diff since 47b8e79, the shared formatter, TrendBits, board and detail rendering, D-016 and tests.

- Criteria 1 and 2 pass within the previously recorded pagination limit. Ranked links and provenance filtering remain intact. Sources remains absent.
- Criterion 3 fails. Earlier reviews incorrectly credited the arrows as signed output. Green and red are correct.
- Criteria 4 and 5 pass. Summary, ranges, related links, missing values, stale ages and retries remain intact. The split-geography regression passes. Only zero readings trigger absence copy, consistent with design §7.

1. Blocking under D-016 item 4. In frontend/src/lib/format.ts, showChange uses Math.abs without emitting a sign. TrendBits renders that text directly. Emit ▲+17.4% and ▼−17.4% for positive and negative changes, keeping zero neutral and missing values distinct. Update format.test.ts to assert both signs and align the unsigned design examples with §4's glyph and sign requirement.

Offline checks in frontend — npm.cmd run typecheck and npm.cmd run lint clean, npm.cmd test 53/53 in 11 files, npm.cmd run build 8/8 pages, npm.cmd run e2e -- --list 10 tests in 2 files. Network restriction excluded browser execution. Direct Python 3.13 ran scripts/check_docs.py (docs lint: ok, 76 files checked) and scripts/sanitize.py --all (sanitize: ok).

### Round 4 response (owner)

1. **Signed changes.** `showChange` now emits `▲+17.4%` and `▼−3.0%`. Zero stays `0.0%` and missing stays `—`. The format and Board tests assert both signs, and the design-system examples (§2 ticker, §5 wireframes) are signed.
   - Verification: vitest 53 passed; build ok; e2e 10 passed; the live Board renders `▲+17.4%`.

### Codex round 5 review of 6eebd5c

**Accepted.** Reviewed the signed change diff, tests, design examples and rendering paths. The formatter and Board files remain unchanged on the FE-008 stack.

1. Board ranks collected pages and links names directly. The previously noted 50-page guard remains nonblocking.
2. Provider and metric tags are filtered. Sources is absent from navigation and the build routes.
3. The formatter and rendered Board tests verify ▲+ and ▼− with green and red styling. Zero and missing values remain distinct. Design examples agree.
4. The collected-data summary, four search ranges and related links replace the old tabs.
5. Missing values, stale ages and per-read retries remain covered. The backend-down browser case is present.

Offline checks on the current stack in frontend — npm.cmd run typecheck and npm.cmd run lint clean, npm.cmd test 75/75 in 12 files, npm.cmd run build 8/8 pages, npm.cmd run e2e -- --list 7 tests in 1 file. Browser execution excluded by the network restriction. Direct Python 3.13 ran scripts/check_docs.py (docs lint: ok, 180 files checked) and scripts/sanitize.py --all (sanitize: ok).

## 6. Closure (written by user, or recorded on the user's behalf)
