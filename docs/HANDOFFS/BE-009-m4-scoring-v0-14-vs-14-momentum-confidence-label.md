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

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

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

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
