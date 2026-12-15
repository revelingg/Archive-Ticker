# BE-009: M4 Scoring v0: 14-vs-14 momentum, confidence, labels, drivers, what's-moving-now report

Task card: [docs/AGENT_QUEUE/BE-009.md](../AGENT_QUEUE/BE-009.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** milestone **M4**. Turn collected observations
  into explainable trend scores on the owner's windows, D-014 ("sub 30 days ... every 2
  weeks"). Each biweekly cycle ends with a ranked **"what's moving now"** report whose
  lines carry their **drivers**, like news beside a stock move (D-013, "how yahoo
  fiunance does it").
- **Read first:**
  - D-010 and D-012 to D-014 in `docs/DECISIONS.md`.
  - `docs/DISCOVERY.md` §4–§5, for the signal roles and sample-estimate rules.
  - `docs/DATABASE.md` (`trend_scores`, observations).
  - `docs/API_CONTRACTS.md` §4–§5 (`ScoreSet`, `TrendRow`, `/trends`,
    `/dashboard/overview`, evidence).
  - The ROADMAP M4 section.
- **Scope:**
  1. **`docs/SCORING.md`** (planned; Codex writes it, and Claude reviews the product
     meaning). It must cover:
     - windows, input normalization per signal family, and minimum observations;
     - the `insufficient_data` rule, confidence and its bands, label thresholds;
     - `score_version`.
  2. **Windows (D-014).** Let `t` be the cycle time. Compare `last14 = [t-14d, t)` with
     `prev14 = [t-28d, t-14d)`.
     - `change_14d` is the headline.
     - `change_7d` is the early warning.
     - The 30-day level gives popularity.
     - Social snapshots are sampled. Compare them only when both windows have
       comparable coverage (DISCOVERY §4). Otherwise the component is `insufficient`.
  3. **Scores per monitored entity and per tracked keyword:**
     - popularity: the 30-day level, as a percentile within the workspace;
     - velocity: the 14-vs-14 change, combined across signal families with documented
       weights;
     - acceleration: velocity against the previous cycle's velocity;
     - confidence: signal-family coverage, observation counts, sample coverage, and
       partial or insufficient quality.

     Write `trend_scores` with `component_scores_json` and `missing_signals_json`.
  4. **Labels:**
     - `rising`, `peaking`, `fading`, `stable` and `insufficient_data`;
     - plus a **seasonal context** label (`seasonal` or `unusual`) only when at least 13
       months of history exist (D-013). Otherwise it is `null`.
  5. **Drivers.** For each score, keep the top N evidence items from the last 14 days:
     - `source_records`, ranked by engagement velocity (plays, or likes as a fallback,
       divided by days since publication);
     - the Trends rising queries linked through `keyword_discoveries`.

     Serve them through `GET /trends/{entity_id}/evidence` (the existing contract). Only
     minimized fields are exposed, and there are never authors.
  6. **Scoring job.** It runs at the end of each `collection_cycle`, after collection,
     and can also run on demand with `python -m app.worker score`. It is idempotent per
     cycle window.
  7. **API.**
     - Implement `GET /trends`, `GET /trends/{entity_id}` and `GET /dashboard/overview`
       per the slice contract.
     - **Contract update, proposed in section 2 for Claude to approve:**
       - add `change_14d` to `TrendRow` and `ScoreSet`;
       - set the default `period` of `/trends/{id}` to `30d`, allowing `7d`, `30d` and
         `90d`;
       - add `GET /reports/moving-now`, which returns `{ cycle_end, buy_or_source:
         [TrendRow], watch: [TrendRow], peaking_or_fading: [TrendRow] }`, each row with
         its top 3 drivers.
- **Exclusions:**
  - Discovery and query expansion, creative-director entities, and posting-rate
    collection: these are M6a (BE-010).
  - Frontend.
  - AI-written explanations: `explanation_summary` stays a deterministic template.
- **Testing:**
  - Labelled synthetic fixtures (`__fixture`).
  - Cover:
    - window boundaries;
    - insufficient coverage;
    - partial-quality propagation;
    - zero vs NULL;
    - acceleration with no previous cycle;
    - seasonal-label gating at 13 months;
    - drivers ranking with no author fields;
    - the report buckets;
    - each endpoint against its contract;
    - workspace isolation.
  - Claude runs the PostgreSQL suite and a real scoring pass on the live Dior Jeans and
    Saint Laurent data.
- **Acceptance criteria:**
  1. `SCORING.md` exists and the code matches it.
  2. Scores and labels are reproducible from fixtures.
  3. A missing or sampled-incomparable signal never produces a number.
  4. Drivers expose only minimized fields.
  5. The endpoints match the approved contract update.
  6. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok. ARCHITECTURE, DATABASE, API_CONTRACTS and ROADMAP are
     updated.
- **Branch:** Claude creates `codex/BE-009-m4-scoring` from `codex/BE-005-m3b-social`.
  Do not commit.
- **Approval gates:** the plan, including the contract proposal, needs Claude's
  approval.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome** — Produce reproducible biweekly entity and tracked-keyword
  scores and an entity report with recent, privacy-safe drivers from committed data.
- **Git state observed** — `codex/BE-009-m4-scoring`, clean on entry.
- **Conflicts for Claude's plan review** — The label constraint and ScoreSet omit
  peaking/fading. API §4 defines 7d/30d as velocity deltas. Preserve those and
  distinguish the new direct 14d comparison below. Collection combines top and
  rising searches, so historical links alone cannot establish rising status.
  Social snapshots lack proof of full coverage. Do not infer it from record counts.
### Proposed plan for Claude's approval

1. Document v0 in `docs/SCORING.md` (planned) and implement pure functions and
   configurable thresholds in backend/app. Use UTC [t-14d,t) vs [t-28d,t-14d).
   In workspace-scoped repositories select committed, unsuperseded observations
   per API §4, separating entity-only and keyword subjects. Compare like series
   within one Trends normalization batch. Require at least half the days in each
   window, exclude stale or missing points, retain partial flags. Use daily
   medians and require positive baseline. Preserve measured zeros. Use the 30d
   median's workspace percentile among comparable peers of the same subject
   type for popularity. Disclose that relative Trends indices measure strength
   within their own range and cannot establish absolute audience size.
2. Proposed starting parameters for review (no existing formula change).
   For each supported family use signed symmetric change 200*(new-old)/(new+old)
   in percent. Weight search, social discussion and video attention equally,
   renormalizing over eligible families. For social compare only equivalent
   time-ordered samples with documented untruncated coverage in both windows
   using like metric medians per sampled record. Exclude hashtag totals and
   relevance feeds. Leave unsupported components null with reasons. Map combined
   change to velocity 50 + change/4. Acceleration is the difference from the
   preceding biweekly velocity, null without both. Confidence is 100 times the
   mean across all three families of coverage fraction times quality (measured
   1, partial 0.5), using distinct days or verified sample coverage. Missing
   families reduce confidence only. No eligible comparison gives null velocity,
   change and confidence and insufficient_data. Medium starts at 30, high at 70.
3. Rising at velocity >=55, fading <=45, otherwise stable. Give peaking
   precedence for a prior rise with current velocity above 45 but below 55
   and popularity >=80. Keep year-over-year 30d level and same-week momentum
   difference separate. Require 13 calendar months and comparable paired
   history at matching resolution. Seasonal if momentum repeats within 5
   velocity points in the same direction, unusual otherwise, null if unsupported.
4. Add an Alembic revision and matching models to extend the label check
   while preserving legacy rows. Record rising membership per discovery
   evidence link during existing ingestion (including overlaps with top queries).
   Leave unknown provenance unclassified. Keep up to ten ranked driver references
   in component JSON alongside inputs, baselines, quality, actual weights and
   seasonal context. Rank recent posts by plays (fallback likes only if absent)
   per day since publication, age floored at one day. Rank verified rising
   queries by collection recency and interleave the lists starting with posts.
   Deduplicate and break ties by ID. Resolve references at read time respecting
   deletion, redaction and EvidenceItem allowlists. Never copy authors or excerpts
   into scores. Use deterministic explanations including missing families.
5. Hook the scoring service into worker.py after committed collection and
   expose offline `python -m app.worker score`. Anchor t to the latest completed
   collection timestamp per workspace for repeat runs. Serialize writes per
   workspace, skip identical subject/window/version inputs and append changed
   recalculations with missing_signals_json. Keep reads on stored scores.

### Proposed API changes and checks

- Extend catalog ScoreSet and TrendRow with nullable numeric change_14d
  (signed comparison above). Add nullable seasonal_context to ScoreSet
  (seasonal or unusual), extend label values for historical compatibility.
  Preserve API §4 current/history selection, freshness and 7d/30d deltas.
  Detail period defaults to 30d with 7d, 30d and 90d allowed.
- Implement thin /api/v1 trends list, detail, evidence and dashboard overview
  routes with contracted filters, pagination, ordering, errors and deferred
  defaults. Use highest supported velocity for lead and descending acceleration
  for most_accelerated. Keep entity reads free of keyword scores.
- GET /api/v1/reports/moving-now returns cycle_end (nullable timestamp),
  buy_or_source, watch and peaking_or_fading arrays of TrendRow extended
  with drivers (up to three EvidenceItem objects). Latest scored cycle only.
  Buy/source for medium or high confidence rising, watch for remaining rising
  or stable with positive 7d delta, last bucket for peaking or fading.
  Rank by descending velocity (ascending for last bucket), then confidence
  descending and entity ID. Empty arrays before scoring.
- Add labelled __fixture tests under backend/tests for boundaries, sparse,
  capped, stale and partial data, zero vs NULL, spikes, missing prior cycle,
  seasonal gate, ranking, privacy, buckets, retries, every endpoint and
  workspace isolation. Update docs index, ARCHITECTURE, DATABASE, API_CONTRACTS
  and ROADMAP with review dates. Run Ruff lint and format check, mypy,
  offline pytest, offline migration checks, docs lint and full sanitization.
  Claude runs PostgreSQL migrations/tests and live-data scoring. No new
  collection modes, discovery expansion, AI, frontend or provider access.

## 3. Plan decision (written by requester or user)

**Approved by Claude (delegated), 2026-12-15, including the contract proposal:**
- `change_14d` uses the symmetric percentage.
- `seasonal_context` is added.
- The `/trends/{id}` period defaults to `30d`.
- `GET /reports/moving-now` is added, with up to 3 drivers per row.
- The 7d and 30d deltas keep their existing meaning.

Notes:
1. **Social components will mostly be null until BE-010** adds coverage-verified
   posting-rate collection. This is expected. The deterministic explanation and
   `missing_signals_json` must say "social: sample coverage unverified" rather than
   just "missing".
2. **All thresholds and weights are v0 configuration.** That covers 55/45, 80, 30/70,
   the equal family weights, and the 5-point seasonal band. Document them in
   SCORING.md as provisional, to be tuned after a few real cycles.
3. **Live check.** Claude will run one `today 1-m` Trends refresh per slice entity
   (about $0.012) before scoring live data, because the stored Dior Jeans series is
   weekly.



## 4. Completion report (written by owner)

- **Summary** - Implemented v0 entity and monitored keyword scores, seasonal
  comparisons, ranked references, the cycle hook and offline score command.
  Catalog reads now include current scores. The five approved GET routes use
  stored scores and resolve active evidence on demand.
- **Files** - Added migration 0005, the scores repository, trends schemas,
  scoring, score_job, score_reads and trends services, the scoring fixture
  suite and SCORING.md. Updated tables, collection persistence, catalog
  schemas/service/routes, cursors, worker, test fixtures, route count,
  cycle order and offline DDL checks. No deletions.
- **Diff** - `git diff` for tracked edits and `git status --short` for new
  files, including those listed above.
- **Commands and results** - Used the backend virtual environment because
  the default Python launcher was inaccessible. From backend:
  - `python -m ruff check` gave `All checks passed!`
  - `python -m ruff format --check` gave `49 files already formatted`
  - `python -m mypy app tests` gave `Success: no issues found in 43 source files`
  - `python -m pytest -m "not postgres" -q --basetemp=".pytest_cache/be009-$([guid]::NewGuid())" --tb=short --disable-warnings`
    gave `70 passed, 60 deselected, 1 warning in 3.57s`. The warning concerns
    Starlette TestClient with httpx. A fresh local base avoids the default
    temp directory permission failure. The fixtures caught numeric precision
    differences on retry and delta reads. Both regressions now pass.
  - `python -m alembic heads` gave `0005 (head)`.
    `python -m alembic upgrade head --sql` and
    `python -m alembic downgrade 0005:0004 --sql` both generated SQL through
    `COMMIT;`. Downgrade requires compatible stored labels.
- **Tests not run and follow-up** - Claude owns PostgreSQL checks, daily
  refreshes and live scoring. This run used synthetic fixtures only. No
  provider calls, package installs or Git writes.
- **Limits** - Existing sample aggregates have no comparable coverage proof.
  Both social scores remain null with the approved reason. Historical query
  links with unknown rising membership are excluded. Search percentiles
  reflect relative index strength, with 100 for a single eligible peer.
  Thresholds are provisional. No scope deviations.
- **Docs updated** - README index, SCORING, ARCHITECTURE, DATABASE,
  API_CONTRACTS and ROADMAP. From the root, `python scripts/check_docs.py`
  gave `docs lint: ok (31 files checked)`. `python scripts/sanitize.py --all`
  gave `sanitize: ok`. No allow markers added.

### Round 1 revisions (Codex, 2026-12-15)

- In `backend/app/services/scoring.py`, omit seasonal context when the
  headline comparison is unavailable. Require five eligible subjects
  including self for popularity. Store `insufficient_peers` in the component
  popularity_reason and explanation, keeping missing_signals family-only.
- `backend/tests/test_scoring__fixture.py` covers weekly history with and
  without daily momentum, one eligible subject through the API, excluded
  levels and groups, and the four-to-five boundary for peaking.
- **Docs updated** in `docs/SCORING.md` for both gates and first-cycle watch.
  Low-confidence rises can enter immediately. Stable rows need a 7d delta.
- Backend virtual environment, from backend:
  - `python -m ruff check` gave `All checks passed!`
  - `python -m ruff format --check` gave `49 files already formatted`
  - `python -m mypy app tests` gave `Success: no issues found in 43 source files`
  - `python -m pytest -m "not postgres" -q --basetemp=".pytest_cache/be009-$([guid]::NewGuid())" --tb=short --disable-warnings`
    gave `72 passed, 60 deselected, 1 warning in 3.76s`.
  - `python -m alembic heads` gave `0005 (head)`.
    `python -m alembic upgrade head --sql | Select-Object -Last 3` and
    `python -m alembic downgrade 0005:0004 --sql | Select-Object -Last 3`
    both ended in `COMMIT;`.
- Root `python scripts/check_docs.py` gave `docs lint: ok (138 files checked)`.
  `python scripts/sanitize.py --all` gave `sanitize: ok`.
  PostgreSQL and live checks remain with Claude. Rerun scoring to refresh
  the latest cycle since existing stored scores are unchanged by this edit.

## 5. Review (written by reviewer: claude)

**Round 1: Claude, 2026-12-15.**

- **Re-run:**
  - From `backend`: ruff and mypy (43 files) clean. **Full pytest, including
    PostgreSQL: 130 passed.**
  - Compose: `alembic upgrade head` to 0005 and `alembic check` are clean.
- **Live check:**
  - Trends collection ran for `dior-jeans` (a `today 1-m` refresh, 124 observations)
    and for `saint-laurent` (its first run, so the 15-month backfill, 396
    observations).
  - `reconcile` then settled 1 run, and `score` scored 2 entities.
- **Results:**
  - **Dior Jeans:**
    - `change_14d` +17.4, velocity 54.3, label `stable`, confidence 22.6 (`low`);
    - missing `social_discussion` and `video_attention`;
    - explanation "social: sample coverage unverified" (correct);
    - 2 post drivers.
  - **Saint Laurent:** `insufficient_data`, which is correct because only weekly
    backfill exists.
  - `/reports/moving-now` is empty on the first cycle, as expected.
- **Findings (blocking):**
  1. **`seasonal_context` is set without a current comparison.** Saint Laurent shows
     `"seasonal"` while its label is `insufficient_data` and all velocity fields are
     null. Seasonal context must be `null` whenever the headline 14-vs-14 comparison
     is unsupported. Add a test.
  2. **Popularity from too few peers.** Dior Jeans has `popularity` 100 with
     `peer_count` 1: a percentile against itself. Require a minimum peer count
     (proposed 5, provisional config in SCORING.md). Below it, popularity is `null`
     with reason `insufficient_peers`. Peaking, which depends on popularity ≥ 80, then
     cannot fire on tiny peer sets. Add a test.
- **Non-blocking:**
  - `change_7d` is null on the first cycle, per API §4 (a velocity delta). The
    moving-now `watch` bucket therefore needs a second cycle. Note this in SCORING.md.
- **Decision:** changes_requested.

**Round 2: Claude, 2026-12-15.**

- **Re-run:** ruff and mypy clean; **full pytest, including PostgreSQL: 132 passed.**
  Compose `alembic check` is clean.
- **Live rescore:**
  - Dior Jeans: `stable`, velocity 54.3, popularity `null` (1 peer), seasonal
    context `seasonal`.
  - Saint Laurent: `insufficient_data`, with seasonal context `null`.
- **Findings 1 and 2:** resolved.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15. M4 scoring v0 is live on the slice.
