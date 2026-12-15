# BE-003: M3a: Apify collection framework, Google Trends via Apify, observations, CSV importer, discovery candidates

Task card: [docs/AGENT_QUEUE/BE-003.md](../AGENT_QUEUE/BE-003.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** milestone **M3a** (ROADMAP). Collect **real, dated search
  interest** for the first slice through Apify, store it as append-only observations
  with full provenance, and expose it through the API. The owner: "continue building";
  their Apify account is on the **free plan ($5 a month total)**: "be very careful and
  only use it to verify it works for now".
- **Read first (in this order):**
  1. `AGENTS.md`: conventions, the sanitization rules, brief comments.
  2. `docs/README.md`: the docs index and precedence.
  3. `docs/DECISIONS.md`, especially:
     - **D-007:** local MVP, APScheduler, Docker Compose, reads precomputed.
     - **D-008:** no login.
     - **D-010:** Saint Laurent and Dior jeans are the slice; smart aliases; seasonal
       scoring.
     - **D-011:** Apify for Google Trends, Instagram, TikTok, and Reddit; local research
       only; data minimization; cost.
  4. `docs/ROADMAP.md` **M3 / M3a**: the mapping rules and spend safety. These are
     binding.
  5. `docs/DATABASE.md` v3, `docs/API_CONTRACTS.md` v1 (§4 series identity and
     selection; §5 Sources and observations), `docs/ARCHITECTURE.md` §2–§5, and
     `docs/DATA_POLICY.md` §2–§4.
  6. Source notes: `docs/data-sources/apify-google-trends.md` and
     `docs/data-sources/google-trends-csv.md`.
- **What exists (verified):**
  - **M1 backend:** FastAPI, a 14-table Alembic baseline, request-scoped workspace
    context, 7 catalog endpoints, and 39 tests.
  - **BE-002:** the seed catalog of 104 designers in `backend/app/seed_data/catalog.json`.
  - **M2 frontend:** catalog and profile. **FE-003** fixed the `io()` prerender issue.
  - Docker Compose runs `db` and `api` on localhost.
  - The owner's 5 local Trends CSVs are in `data/imports/trends_csv/` (gitignored).
    **Read them as test inputs only; never commit them or copy them into fixtures
    verbatim.**
- **Scope (included):**
  1. **Migration (a new Alembic revision, never edit 0001):** create `keyword_discoveries`
     and `discovery_evidence` per DATABASE.md v3, plus anything else M3a needs (name
     it in the plan).
  2. **Provider framework:** a typed adapter protocol (`health_check`, `capabilities`,
     `collect`, `normalize`, `validate`) and a registry keyed by `data_sources.name`.
  3. **Apify client:** start an Actor run, poll it, fetch the dataset, and read the run's
     reported cost.
     - Settings: `APIFY_API_TOKEN` (`SecretStr`, never logged), `APIFY_LIVE` (default
       **false**), `APIFY_MONTHLY_BUDGET_USD` (default **1.00**).
     - **Budget guard:** before a run, the month-to-date `ingestion_runs.cost_estimate`
       plus the configured per-run ceiling must stay at or under the budget. If not,
       refuse and record `skipped` with a reason. With `APIFY_LIVE=false`, the client
       never calls the network: it raises a clear "live disabled" result and records a
       skipped run.
  4. **Google Trends via Apify** (`apify/google-trends-scraper`), mapped per the source note:
     - the inputs are `searchTerms` (the entity's terms, **together**, up to 5),
       `timeRange` (`today 5-y` for backfill, `today 3-m` for refresh), `geo=US`, and a
       small `maxItems`;
     - `value[]` and `hasData[]` per term: `hasData=false` or a value of 0 becomes
       `quality_status=insufficient` with a null value; `isPartial` becomes `partial`;
     - one run is one comparison group, recorded in `methodology_version`;
     - store keyword-level series, plus the **entity-level alias sum**
       (`keyword_id IS NULL`). When any term in a period is insufficient, the sum for
       that period is `partial` (with a note);
     - `relatedQueries_top` and `relatedQueries_rising` become `keyword_discoveries`
       (pending), with `discovery_evidence`.
  5. **CSV importer** for the owner's exports, with the same mapping and comparison
     groups. Register it as `trends_csv`: `approval_status=pending`, `enabled=false`,
     and it refuses to run unless enabled.
  6. **Worker:** a separate process (Compose service `worker`) with APScheduler.
     **The schedule is disabled unless `WORKER_SCHEDULE_ENABLED=true`.** A CLI runs one
     collection on demand: `python -m app.worker collect --source apify_google_trends
     --entity <id|slug> [--dry-run]`.
     - It is idempotent. Runs are recorded in `ingestion_runs`, including on failure.
     - It collects only entities with `status=active` and `monitoring=true`.
  7. **Seed updates:**
     - Add the entity **Dior Jeans** (`garment`, parent Dior, aliases "Dior Denim" and
       "Dior Denim Jeans").
     - Add `data_sources` rows: `apify_google_trends`
       (`approval_status=approved`, enabled) and `trends_csv` (pending, disabled).
     - **Seed `monitoring=false` for all designers except the slice entities** (Saint
       Laurent and Dior Jeans), so no scheduled run can touch the other 104.
  8. **Endpoints, per API_CONTRACTS v1:**
     - `GET /api/v1/sources`, with the derived health.
     - `GET /api/v1/entities/{id}/observations`, with the series identity, selection,
       ordering, and `[from, to)` rules from §4.
- **Explicit exclusions:**
  - Instagram, TikTok, and Reddit are **M3b**.
  - Scoring and the trends endpoints are **M4**.
  - Frontend work is Claude's.
  - Any live Apify call: **Codex's sandbox has no network, so you cannot and must not
    try.** Claude runs one live verification afterwards.
- **Testing:**
  - Use **labelled fixture outputs** with the documented Apify output shape
    (`__fixture` in the file name or path), made from **synthetic** values.
  - Cover:
    - the `hasData` / 0 / `isPartial` mapping;
    - the alias sum, including partial propagation;
    - comparison-group separation;
    - idempotent re-import;
    - the budget guard (refuse, record a skipped run);
    - `APIFY_LIVE=false` never touches the network;
    - the token never appears in logs, errors, or `ingestion_runs`;
    - CSV importer refuses while disabled;
    - related queries become pending discoveries;
    - the observations endpoint (series key, one point per `measured_at`, superseded
      rows excluded, ordering, bounds);
    - the `/sources` health derivation;
    - migration upgrade from head-1, and `alembic check`.
  - Offline: ruff, format, mypy, and `pytest -m "not postgres"`. Claude runs the postgres
    suite and Compose.
- **Security, privacy, compliance:**
  - No credentials in code, fixtures, handoffs, logs, or `ingestion_runs`.
  - No personal data. Trends has none, but the code paths must already respect D-011
    minimization for M3b.
  - The sanitizer must pass: `python scripts/sanitize.py --all`. Never paste your
    sandbox's temp paths into this handoff.
- **Acceptance criteria (each one verifiable):**
  1. The migration upgrades a v1-baseline database, and `alembic check` is clean.
  2. With fixtures, one `collect` run writes the keyword and entity series with correct
     quality states, comparison group, provenance, and a run record. A re-run adds no
     duplicates.
  3. The budget guard and `APIFY_LIVE=false` are proven by tests: there is no network
     path when disabled.
  4. Related queries become pending `keyword_discoveries` with evidence.
  5. `GET /sources` and `GET /entities/{id}/observations` match API v1 and are tested.
  6. The seed is idempotent: it adds Dior Jeans and the two `data_sources` rows, and
     only the two slice entities are monitored.
  7. ruff, format, mypy, and the offline pytest are green. `check_docs.py` and
     `sanitize.py --all` are ok. ARCHITECTURE, DATABASE, README, and the source note are
     updated wherever the implementation refines them.
- **Commands for section 4:** the offline checks above, plus
  `python -m app.worker collect ... --dry-run` against fixtures.
- **Network steps for Claude** (list them exactly in section 2): dependency installs
  (for example `apscheduler`, and an HTTP client if needed), the Compose rebuild, and the
  migration.
- **Branch/worktree expectations:** `codex/BE-003-m3a-apify-trends`, which Claude creates
  from `claude/D-011-apify-sources` after DOC-005 is accepted. Do not commit.
- **Approval gates:** none for building. Live spend is limited to Claude's single
  verification run, within the owner's free $5.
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
