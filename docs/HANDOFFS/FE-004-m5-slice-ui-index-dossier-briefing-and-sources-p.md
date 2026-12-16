# FE-004: M5 slice UI: Index, Dossier, Briefing and Sources pages on the live API

Task card: [docs/AGENT_QUEUE/FE-004.md](../AGENT_QUEUE/FE-004.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** M5 completes the first vertical slice. The owner opens the app and sees a real, explained trend: the ranked Index, a Dossier with scores, per-family charts, evidence and method notes, the Briefing and source health.
- **Background and relevant decisions:** ROADMAP M5. D-007 (local MVP), D-013 (drivers shown like news on a stock page), D-014 (14-vs-14 momentum, "what's moving now"). FRONTEND_DESIGN_SYSTEM §4–§9 and specification §10, §10.5, §24.2. Backend M4 (BE-009) and KB-1 (BE-010) are completed.
- **Scope (included):** the routes `/` (Briefing), `/index` (Index), `/index/[entityId]` (Dossier) and `/sources` (Sources); the masthead folio (data as of) and the ticker band; typed API reads; the loading, empty, error and stale states on every view.
- **Explicit exclusions:** discoveries, watchlists, alerts and preferences (later milestones); Watch actions; KB relationship panels beyond the `related` list already in the trend payload; any backend change (if a contract gap appears, it is raised on this card and not patched here).
- **Dependencies and prerequisites:** the backend running locally with migrations applied; the existing data (1,578 observations and 4 trend scores on 2026-12-16).
- **Relevant repository paths and documents:** `frontend/src/app/**`, `frontend/src/components/**`, `frontend/src/lib/api/**`; `docs/API_CONTRACTS.md` §4–§5; `docs/SCORING.md`; `docs/FRONTEND_DESIGN_SYSTEM.md`.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** read-only `GET /dashboard/overview`, `/reports/moving-now`, `/trends`, `/trends/{id}`, `/trends/{id}/evidence`, `/entities/{id}/observations` and `/sources`, through the generated `openapi-fetch` schema (`npm run gen:api`).
- **Database implications and migrations:** none.
- **Data/provider permissions (if relevant):** evidence excerpts are shown only when the API returns them (expired or withheld excerpts are already filtered server-side). No direct provider calls.
- **Error, missing-data, and failure behavior:** follows design-system §6 and §7. NULL and insufficient values render as `—` with the reason, never 0. Stale values carry a Stale tag with their age. Gaps break the chart line. A failed or unconfigured source shows a named empty state and the app keeps working. An API failure shows an inline error with retry.
- **Security, privacy, compliance requirements:** the backend is called server-side only (existing client); no new env vars or secrets; external evidence links use `rel="noopener noreferrer"`.
- **Acceptance criteria (each one verifiable):**
  1. `/index` lists trend rows from `GET /trends` with the §10.1 columns. Sorting and filtering (type, label, confidence, signal) are URL-driven and survive reload.
  2. `/index/[entityId]` shows the score cluster, the explanation summary, the method note with missing components named, one chart per signal family from real observations (gaps as breaks), evidence (drivers) and related entities.
  3. `/` shows the lead, most accelerated, the "what's moving now" groups and source freshness. Non-slice fields are hidden, not faked.
  4. `/sources` shows every source with approval status, derived health, last success and the last error.
  5. With the backend stopped, or a source in `failed` health, the pages render named error or empty states without crashing (verified in e2e by route interception).
  6. The numeric rules hold: null never renders as 0; stale shows its age; measured zero shows `0`.
  7. Keyboard navigation reaches the table sort controls, filters and links; reduced motion stops the ticker.
- **Required tests and exact expected verification:** `npm run typecheck`, `npm run lint`, `npm test` (unit: the formatting and null rules, sorting/filter param handling, chart gap segmentation, state components) and `npm run e2e` (one spec per page against the live API, plus the failure scenarios) all pass; `npm run build` succeeds; then a manual walkthrough on the dev server.
- **Commands the owner is expected to run:** none for review; the owner walkthrough uses `docs` run instructions.
- **Branch/worktree expectations:** `claude/FE-004-slice-ui`, stacked on `codex/BE-010-kb-store`.
- **Approval gates and open questions for the user:** none for the plan. Adding the `recharts` dependency follows the CLAUDE.md stack. The merge into `main` is batched as a release escalation.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:** see §1; the four slice pages on the live API with full state handling.
- **Ambiguities / conflicts found:** the route `/index` names the page "Index" while Next treats `index` as an ordinary segment, which works. The Briefing's discoveries and alerts tiles are omitted until their phases (API §5 returns `null`/`[]`). Period selection on the Dossier uses `period=7d|30d|90d`.
- **Git state observed (branch, `git status` summary):** new branch `claude/FE-004-slice-ui` from `a6a26c2` (BE-010 completed); clean tree.
- **Plan (files, steps, tests, risks):**
  1. `npm i recharts`; regenerate `schema.d.ts` with `gen:api` against the running backend.
  2. `src/lib/api/reads.ts`: typed server-side fetchers that return `{data}` or a typed error state. `src/lib/format.ts`: the numeric rules (null reason → `—`, stale age, signed deltas, mono formatting).
  3. Components: `ScoreCluster`, `TrendTable` (sortable header links), `FilterBar` (GET form), `FreshnessTag`, `SignalChart` (client, Recharts; nulls split into segments, never interpolated), `EvidenceList`, `MethodNote`, `SourceTable`, `TickerBand` (reduced-motion static), plus the existing `States`.
  4. Pages: `app/page.tsx` (Briefing), `app/index/page.tsx`, `app/index/[entityId]/page.tsx`, `app/sources/page.tsx`; each dynamic read sits under `Suspense` with a skeleton (the FE-003 Cache Components lesson); `not-found` for unknown entities; the masthead folio uses `data_as_of`.
  5. Tests: vitest for format, the filter/sort params, chart segmentation and the components' states; Playwright specs per page against the live API, plus route-interception cases for a 500 response and a failed source.
  6. Docs: update FRONTEND_DESIGN_SYSTEM (implemented status), ROADMAP M5 and the run instructions; bump `Last reviewed`.
  - **Risks:** only 4 scores exist, so the Index is short (tests assert structure, not counts); Recharts must stay client-only; performance of per-family series on long histories (bounded by `period`).

## 3. Plan decision (written by requester or user)

- **User, 2026-12-16 (recorded by claude):** approved. Asked "Do you approve the M5 plan, and do you want the merge to main after M5 or now?", the owner answered "yes". The plan is approved as written; the merge into `main` is batched after M5 and needs the owner's confirmation at release time.

## 4. Completion report (written by owner)

- **Delivered:**
  - **Pages:** `/` Briefing (lead, most accelerated, the three "what's moving now" groups with drivers, source freshness), `/index` Index (§10.1 columns; URL-driven sort and filters; pagination), `/index/[entityId]` Dossier (score cluster, explanation, method note naming missing families and weights, signals by family, evidence, related, 7d/30d/90d period), `/sources` Sources.
  - **Shell:** the masthead folio ("Data as of" from `data_as_of`), a ticker band hidden while empty, and nav with the active page marked.
  - **Not-found:** unknown and malformed ids (404/422) show a not-found page.
  - **Dependencies:** `recharts` added; `schema.d.ts` regenerated, since the old file predated M3/M4.
- **Files:**
  - `src/app/{page.tsx,index/page.tsx,index/[entityId]/{page,not-found}.tsx,sources/page.tsx}`;
  - `src/components/{TrendBits,TrendTable,SignalChart,FamilySignals,Evidence,SourceTable,NavLinks,Masthead,States}.tsx`;
  - `src/lib/{format,trends}.ts` with their tests, and `src/lib/api/reads.ts`;
  - `e2e/slice.spec.ts`.
- **Deviations from the plan:**
  1. **Charts are one per series, grouped by family, not one per family.** Today's social and video families hold 7 single snapshots whose values range from 20 to 668K. Lines on a shared axis drew nothing useful and would mislead. Series with at least two points get their own chart. Single observations are listed as latest values. FRONTEND_DESIGN_SYSTEM §5 and §6 are updated to match.
  2. **Failure e2e uses a second UI instance, not route interception.** The pages call the API server-side, which Playwright cannot intercept. `E2E_DOWN_BASE_URL` points at an instance with `API_BASE_URL` on a closed port; the failed-source rendering is covered by component tests. This is documented in `frontend/README.md`.
- **Verification (all on branch head):**
  - `npm run typecheck` ok; `npm run lint` ok; `npm test`: 36 passed; `npm run build` ok (all routes partially prerendered).
  - `npm run e2e` against a production build on 127.0.0.1:3002 with the down instance on 3001: 10 passed (7 slice and 3 catalog), three consecutive runs.
  - Screenshots of all four pages were reviewed against the live API (data as of 15 Dec 09:24 UTC).
  - `python scripts/check_docs.py` ok.
- **Acceptance criteria:**
  1. Index sort and filter are URL-driven and survive reload: covered by e2e.
  2. Dossier sections, charts from real observations with gap breaks, evidence and related: e2e plus unit tests on `toChartRows` and `splitSeries`.
  3. Briefing panels; non-slice fields are hidden: e2e.
  4. Sources table: e2e plus component tests.
  5. Backend down, and a failed source: the e2e down instance plus component tests.
  6. Numeric rules: unit and component tests (null renders as a dash with a reason; measured zero renders as `0`; stale shows its age).
  7. Keyboard reach: e2e; reduced motion is handled by the global CSS rule, and charts never animate.
- **Known limits:** only two entities have trends today, so the Most accelerated and Moving-now groups show their empty states until a second scoring cycle. The explanation summary is the backend's text, including its codes (e.g. `insufficient_peers`).
- **Docs updated:** frontend/README.md, README.md, ROADMAP.md (M5 in review), FRONTEND_DESIGN_SYSTEM.md §5–§6, ARCHITECTURE.md.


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

### Round 1 response (owner)

1. **Observation quality and staleness are now visible.**
   - `pointStatus()` in `src/lib/trends.ts` flags anything not `measured` (partial, unknown and so on). It marks a point stale when it was collected longer ago than its source's `expected_cadence_hours`, which the Dossier now reads from `GET /sources`. This holds even when the score itself is fresh.
   - Snapshots get a Quality column with the quality word and either "Stale · age" or "age ago".
   - Each chart has a "Latest point" status line, and its tooltip names non-measured qualities; `toChartRows` keeps a per-point quality map.
   - The date column is renamed "Measured at", so it isn't confused with the quality word "Measured".
   - Tests: `pointStatus` (a stale measured zero, a fresh partial point, no cadence means not stale), the chart quality map, and a `FamilySignals` component test (a stale measured `0` and a partial value).
2. **Retry links keep the failed view.**
   - Evidence errors now have a retry link.
   - All Dossier retries use `dossierHref(id, period)`.
   - The Index retry uses `indexRetryHref(p)`, which keeps filters, sort and cursor.
   - Tests: unit tests for both helpers, plus e2e assertions on the down instance (`period=30d` kept; `sort`, `label` and `cursor` kept).
3. **Verification:** typecheck and lint ok; 43 unit and component tests pass; build ok; e2e 10 passed in each of three runs against the production build and the down instance. The Dossier screenshot shows Partial and Stale · 39h on the search-interest series, and Measured · 39h ago on the social snapshots (weekly cadence).

## 5. Review (written by reviewer: codex)

Reviewed the diff from a6a26c2 to HEAD, page reads, rendering, tests and docs against API §4–5 and design §7. In frontend, `npm.cmd run typecheck` and `npm.cmd run lint` passed without diagnostics, `npm.cmd test` passed 36 tests across 8 files and `npm.cmd run build` generated 9/9 static pages. `npm.cmd run e2e -- --list` discovered 10 tests. Network restrictions precluded live tests and walkthrough.

**Criteria**

1. Index columns, sort links and four URL filters present.
2. Dossier sections present. Grouping separate scales by family is reasonable. See finding 1.
3. Briefing includes lead, acceleration, report groups and freshness.
4. Sources renders approval, health, success and error fields.
5. Down-instance and failed-source component coverage are reasonable for server reads. Retry is incomplete.
6. Zero and null formatting pass unit checks. Stale observations fail the age requirement.
7. Keyboard controls and reduced-motion CSS present. Browser behavior unverified here.

Docs describe the chart and failure-test choices. Keep the existing quality and retry requirements.

**Decision – changes_requested. Blocking changes**

1. In FamilySignals, non-null snapshots ignore quality_status. In trends.ts, toChartRows discards quality_status and collected_at before SignalChart can display them. A stale numeric point looks measured even when the overall score is fresh. Preserve and expose stale status with age and partial flags for both presentations. Test stale and partial numeric points, including zero.
2. In the Dossier, evidence-only failure passes no retryHref to ErrorState and trend retry loses the selected period. Index retry calls indexHref(p, {}), which clears the cursor. Provide retry for evidence and preserve the failed view's period or pagination on transient errors. Add regression tests for these links.

### Round 2 review

Reviewed `git diff 9e2cda5 HEAD -- frontend` against design §7 and API freshness rules. Criteria 1, 3, 4 and 7 retain the prior findings of coverage. For 2 and 6, latest chart and snapshot quality, age and measured zero are now covered. For 5, evidence retry and preservation of period, sort, filters and cursor are fixed.

**changes_requested**

1. In Dossier, when only GET /sources fails, the new cadence lookup silently substitutes an empty map. With successful observations, even an overdue measured point then loses its Stale marker without warning or retry. Show an inline freshness error with a period-preserving retry when sources fails, keep the observations visible and distinguish this failure from a successful null cadence. Test this partial failure. The backend-down case exits on trend failure and cannot cover it.

In frontend, `npm.cmd run typecheck` and `npm.cmd run lint` passed without diagnostics, `npm.cmd test` passed 43/43 in 9 files, `npm.cmd run build` generated 9/9 pages. `npm.cmd run e2e -- --list` listed 10 tests in 2 files. Live browser checks and walkthrough excluded by the network restriction. With backend/.venv/Scripts/python.exe, `scripts/check_docs.py` returned "docs lint: ok (76 files checked)" and `scripts/sanitize.py --all` returned "sanitize: ok". Design §7 already specifies inline retry.

### Round 2 response (owner)

1. **A sources-only failure is now visible, not silent.**
   - The Dossier passes the sources read result to a new `SignalsSection` component.
   - When it fails, observations stay visible, and an inline "Freshness unavailable" error appears with a retry that keeps the period (`dossierHref`).
   - Each value shows "Freshness unknown · age ago" instead of no marker: `pointStatus(..., cadenceKnown=false)` returns `stale: null`.
   - A successful null cadence is distinct: no error, no stale marker.
   - Tests in `SignalsSection.test.tsx`:
     - sources failing while observations load: alert, period-preserving retry, `0` still shown, "Freshness unknown", no stale marker;
     - loaded cadence with an overdue point: Stale, no alert;
     - successful null cadence: neither;
     - observations failure: same retry.
   - The `pointStatus` unknown case is unit-tested.
2. **Verification:** typecheck and lint ok; 48 unit and component tests pass; build ok; e2e 10 passed in each of two runs (production build and down instance).

### Round 3 review

**Accepted.** Reviewed `git diff add1dc3 HEAD -- frontend` against design §7. Criteria 1, 3, 4 and 7 retain the prior review coverage for Index controls, Briefing groups, Sources fields and keyboard/reduced motion. For 2, 5 and 6, the Dossier keeps observations including measured zero visible on a sources-only failure, shows unknown freshness with age and provides an inline retry preserving the period. Tests distinguish successful null cadence, overdue data and observation failure. No outstanding findings or contract changes.

In frontend, `npm.cmd run typecheck` and `npm.cmd run lint` passed without diagnostics, `npm.cmd test` passed 48 tests in 10 files and `npm.cmd run build` generated 9/9 pages. `npm.cmd run e2e -- --list` discovered 10 tests in 2 files. Network restrictions prevented independent live runs and walkthrough.

## 6. Closure (written by user, or recorded on the user's behalf)

- **2026-12-16, Claude (delegated, D-005):** closed after Codex accepted round 3 with no outstanding findings. M5's remaining acceptance step is the owner walkthrough (ROADMAP M5). The merge into `main` follows it and needs the owner's confirmation at release time.
