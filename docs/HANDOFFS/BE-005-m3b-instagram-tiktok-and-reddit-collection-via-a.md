# BE-005: M3b: Instagram, TikTok and Reddit collection via Apify for the slice (minimized, fixture-tested)

Task card: [docs/AGENT_QUEUE/BE-005.md](../AGENT_QUEUE/BE-005.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** milestone **M3b** (ROADMAP). Add social
  signals for the two slice entities, Saint Laurent and Dior Jeans, using the Actors
  the owner chose. The owner's direction (2026-12-15): "use the same dior jeans search
  term to make the basis before we make it complex in later phases". So keep one
  simple query per entity now; smart aliases and multi-query come in M6. The Apify
  plan stays free for now, and the owner will upgrade later.
- **Read first:**
  1. `AGENTS.md`.
  2. `docs/README.md`.
  3. D-010 and D-011 in `docs/DECISIONS.md`.
  4. The ROADMAP M3b section and the "Both halves" acceptance.
  5. `docs/DATA_POLICY.md` §2–§4.
  6. `docs/DATABASE.md` v3 (observations, source_records).
  7. **All three source notes.** They are binding for fields, allowlists, retention,
     links, costs, and the live-verification facts from DOC-006:
     - `docs/data-sources/apify-instagram.md`;
     - `docs/data-sources/apify-tiktok.md`;
     - `docs/data-sources/apify-reddit.md`.
  8. The M3a code, which you extend rather than fork: `app/providers/apify.py`,
     `app/providers/trends.py`, `app/repositories/collection.py`,
     `app/services/collection.py` and `app/worker.py`.
- **What exists (verified):**
  - M3a is done: BE-003 and BE-004, 79 tests including PostgreSQL, and one live
    Trends backfill.
  - Cost settlement re-reads the run after the dataset fetch.
  - All four Actors below ran live on 2026-12-15 with "dior jeans". The shapes and
    returned fields are in the source notes. Each returned author or personal fields
    that **must be dropped before persistence**.
- **Scope (included):**
  1. **Migration 0003:**
     - Add `source_records.excerpt_redacted_at` (timestamptz, nullable).
     - Add `source_records.source_status` (`active` or `deleted`, default `active`).
     - Add anything else per-entity source configuration needs (name it in the plan).
  2. **Per-entity source configuration.** Store it per workspace, without hard-coding.
     For each entity:
     - one search query (default: the canonical name, for example "Dior Jeans");
     - one Instagram hashtag (default: the canonical name, lowercased, with
       non-alphanumeric characters removed, for example `diorjeans`);
     - an optional official brand profile for reels. Seed it for the slice only:
       Saint Laurent → `ysl`; Dior Jeans → its parent's `dior`.
     These are public brand accounts. **No personal accounts may ever be configured.**
  3. **Adapters, following the M3a adapter protocol and registry.** Each sends only
     the inputs listed here and **never** enables charged add-ons, comments,
     transcripts, downloads or session tokens.
     - `apify_instagram`:
       - (a) `apify/instagram-hashtag-scraper`: the hashtag, `resultsType=posts`, a
         small `resultsLimit`.
       - (b) `apify/instagram-reel-scraper`: the brand profile, a small
         `resultsLimit`.
       - (c) `apify/instagram-scraper` details on the hashtag tag page, for
         `postsCount`. **A 0 or missing value gives NULL/unknown**: it is not
         trusted (DOC-006).
     - `apify_tiktok`: `clockworks/tiktok-scraper`, `searchQueries=[query]`,
       `searchSection=/video`, a small `resultsPerPage`. The per-run
       `maxTotalChargeUsd` is **max(computed ceiling, 0.50)**, which is the Actor's
       minimum. Exclude `isAd` and `isSponsored` items from the metrics.
     - `apify_reddit`: `trudax/reddit-scraper-lite`, `searches=[query]`,
       `searchPosts=true`, comment, community and user searches off,
       `skipComments=true`, `includeMediaLinks=true`, `sort=new`, a small `maxItems`,
       **no `sessionToken`**.
  4. **Minimization before persistence.** This is a pure function, with tests.
     - Keep only the source note's allowlisted metadata in `raw_metadata_json`.
     - Use `external_id` = the post or video ID.
     - Build links from IDs only: Instagram `/p/<shortCode>/`, Reddit
       `/comments/<id>/`. TikTok gets no link.
     - Store a caption or title excerpt (≤ 280 characters), with @handles and URLs
       stripped.
     - Drop all owner, author, mention, tagged, comment, music and media URL fields.
     - A test asserts that no field name or value from the dropped set reaches the
       database.
  5. **Observations, per source-note metrics, one snapshot per run:**
     - `measured_at` is the run's collection time, and `value_nature=sampled`, except
       the hashtag total, which is `raw`.
     - `metadata_json` records the sample size and coverage.
     - Hidden counts (−1 or null) follow the aggregate-quality table: all hidden →
       NULL/unknown; some hidden → a partial subtotal.
     - `source_records` dedups by `external_id`. A re-seen post updates nothing
       except a new observation snapshot.
  6. **Retention job:** a worker command (`python -m app.worker redact`) that NULLs
     `title` and `text_excerpt` 90 days after `collected_at`, including evidence, and
     sets `excerpt_redacted_at`. It is idempotent and tested.
  7. **Seed:** add `data_sources` rows `apify_instagram`, `apify_tiktok` and
     `apify_reddit` (approved per D-011, enabled). Monitoring stays slice-only.
  8. **Worker:**
     - `collect --source <name> --entity <slug> [--dry-run]` for each new source.
     - Schedule: Trends daily; **social sources weekly by default**, set by
       `SOCIAL_SCHEDULE` (`weekly` or `daily`). The schedule stays disabled unless
       `WORKER_SCHEDULE_ENABLED=true`.
     - Per-run result caps come from settings, with defaults of 20 for posts and
       videos and 3 for reels and hashtag details.
  9. **API:**
     - `/sources` lists the new sources with health.
     - `/entities/{id}/observations` serves the new metrics under the existing
       series-identity rules. No new endpoints.
  10. **Worker reconciliation (BE-003 finding 5):**
      - `python -m app.worker reconcile` finds runs left `running` past a timeout.
      - For each, it re-reads the Apify run if a run ID is recorded, settles the
        cost, and marks the run failed or succeeded without re-ingesting.
      - With no network or no ID, it keeps the ceiling and marks the run `failed`
        with `stale_run`.
- **Explicit exclusions:**
  - `clockworks/tiktok-hashtag-scraper`.
  - `apify/instagram-hashtag-analytics-scraper`: unapproved.
  - Scoring (M4).
  - Frontend.
  - Multi-query or alias expansion (M6).
  - Any live call: Codex has no network.
- **Security and privacy:**
  - D-011 local research only.
  - No author identities, comment text, or personal handles in the code, fixtures,
    docs or database.
  - Fixtures are **synthetic**, use the documented field names (including the
    personal fields, filled with obviously fake values), and are labelled `__fixture`.
  - The token never appears in logs, errors or runs.
  - sanitize `--all` passes.
- **Acceptance criteria:**
  1. Migration 0003 upgrades from 0002, and `alembic check` is clean.
  2. Each adapter, run against fixtures, writes the source-note metrics with correct
     quality, provenance and cost. A re-run adds no duplicate `source_records`.
  3. The minimization test proves that no dropped field or value persists, and links
     are built from IDs only.
  4. The TikTok cap is ≥ 0.50 and the budget guard reserves it. There are no charged
     add-ons in any input (an input-snapshot test).
  5. Instagram `postsCount` 0 or missing gives NULL/unknown.
  6. The redaction and reconciliation commands are idempotent and tested.
  7. The seed is idempotent, and the new sources appear on `/sources`.
  8. ruff, format, mypy and the offline pytest are green. check_docs and
     sanitize `--all` are ok. DATABASE, ARCHITECTURE, README, ROADMAP and the three
     source notes are updated where the implementation refines them.
- **Claude's verification afterwards:** the PostgreSQL suite and Compose, plus **one
  live smoke run per new source** on the free plan, Reddit's being its first. Claude
  records the cost.
- **Branch:** Claude creates `codex/BE-005-m3b-social` from
  `codex/BE-003-m3a-apify-trends` (unmerged). Do not commit.
- **Approval gates:** the plan needs approval (Claude, delegated). Live spend stays
  limited to Claude's smoke runs.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Extend M3a for local research on Saint Laurent and Dior Jeans.
  Collect minimized Instagram, TikTok and Reddit snapshots with one query per entity,
  enforce spend and retention limits, recover stale runs and verify offline.
- **Ambiguities / conflicts found:** For Claude's approval, interpret the notes' daily
  language as per-collection snapshots on the configured cadence (weekly by default).
  Keep publication timestamps separately. Use Reddit sort=new as requested, with
  actual ordering and coverage unverified until Claude's smoke test. Reddit has no
  recorded live result in its note. Propose a 30-minute stale threshold above polling time.
- **Git state observed (branch, `git status` summary):** `codex/BE-005-m3b-social`, clean.
- **Plan (files, steps, tests, risks):**
  1. In Alembic 0003 and app/models/tables.py add nullable timestamptz
     excerpt_redacted_at and checked source_status (active default or deleted).
     Add entity_social_settings keyed by workspace_id and entity_id with search_query,
     instagram_hashtag and nullable instagram_profile. Enforce workspace ownership
     and restrict profiles to the two approved brand mappings at seed and dispatch.
     In app/seed.py insert missing settings using canonical names and normalized tags,
     seed ysl and dior for the slice and the three approved enabled sources. Preserve
     existing overrides, disabled states and monitoring scope on repeat seeds.
  2. Extend app/providers/apify.py, the Trends adapter protocol and the collection
     service registry for bounded multi-item responses while retaining Trends' one
     comparison group and disabled CSV path. Add social adapters for the five scoped
     Actors. Run Instagram posts, optional brand reels and tag details sequentially
     as distinct ingestion runs. Snapshot-test exact section 1 inputs and no extras.
     Configure limits of 20 posts/videos and 3 reels/details. Reserve each Actor's
     item cost plus start fee and platform margin under the existing lock, applying
     the TikTok $0.50 floor to both reservation and dispatch. Keep live, approval,
     monitoring, pricing and concurrency gates. Dry runs neither write nor dispatch.
  3. Save validated provider run IDs in request_json immediately after launch,
     preserving them through settlement. Re-read billing after fetch and retain
     ceilings when uncertain. In app/repositories/collection.py and app/services/collection.py
     reconcile stale scoped Apify runs by ID outside DB transactions, then conditionally
     finalize still-running rows under lock without ingestion. Map terminal results,
     keeping the ceiling and failing with stale_run when unavailable or unresolved.
     Test duplicate reconciliation, no ID, offline, incomplete billing and races.
  4. Pure social normalization validates IDs and typed metadata against each note,
     strips URLs and handles before truncating excerpts to 280 characters, constructs
     only permitted ID links and discards other payload fields. Exclude TikTok ads
     and sponsorships and reject non-post Reddit rows. Deduplicate within samples.
     Persist immutable scoped records by source and external ID. Append run-keyed
     entity observations atomically with provenance, collection time and coverage.
     Map posts to Instagram counts/likes/comments, reels to plays and details to
     raw total (zero/missing unknown). Use sampled metrics otherwise, preserving
     families and all TikTok and Reddit metrics. Test hidden-only, mixed, real zero,
     empty, replay and fresh captures without refreshing original text or dates.
  5. Extend app/worker.py and settings for collect, redact, reconcile and opt-in
     scheduling (daily Trends, SOCIAL_SCHEDULE weekly or daily). Redact social
     titles, excerpts and dependent copies at 90 days even for evidence, immediately
     on confirmed deletion with deleted status. Preserve references and prevent
     restoration. Test boundaries, idempotence and cross-workspace isolation.
  6. In backend/tests use labelled __fixture synthetic payloads and mocked HTTP.
     Inspect persisted rows for forbidden keys and sentinel values, check safe
     errors, budget boundaries, seed repeats, health and series identity through
     existing endpoints. Run offline pytest, Ruff lint and format checks, mypy,
     offline migration SQL and history checks, docs lint, sanitization and queue
     validation. Claude verifies PostgreSQL 0002 to 0003, alembic check, Compose
     and live costs. Update README, DATABASE, ARCHITECTURE, ROADMAP, settings
     examples and all three source notes with applicable review dates.

## 3. Plan decision (written by requester or user)

**Approved by Claude (delegated), 2026-12-15.** The ambiguity resolutions are accepted:
- per-collection snapshots on the configured cadence;
- `sort=new`, with Reddit coverage unverified until the smoke run;
- a 30-minute stale threshold.

Conditions:
1. **Per-Actor pricing settings.**
   - Each Actor gets its own result price, start fee and margin in settings. Document
     the free-tier values in `.env.example` as comments, as M3a does.
   - Zero or missing pricing for an Actor blocks dispatch for that Actor only
     (`pricing_required`).
2. **Instagram runs are reserved separately.** Each of the three runs is reserved and
   settled on its own. When the budget refuses one, the others still proceed and the
   refusal is recorded as `skipped`.
3. **Reconciliation never re-ingests,** as the plan says. It must also never start a
   new Actor run.


## 4. Completion report (written by owner)

- **Summary:** Implemented migration 0003, scoped settings, three seeded sources,
  five bounded Actor paths, independent admission and cost settlement, minimized
  immutable posts and 14 snapshot metrics. Added daily expiry, confirmed deletion
  handling, opt-in cadence and stale run reconciliation. Existing read endpoints
  serve the new data unchanged.
- **Files created / modified / deleted:** New backend/alembic/versions/0003_social.py
  and backend/app/providers/social.py. Updated backend models, providers, seed and
  collection repositories, collection service, worker and four test files, plus
  .env.example, docker-compose.yml, docs below and the task records. No deletions.
- **Diff:** `git diff` plus the two untracked files above. See `git status --short`.
- **Commands actually run and their results:** Used backend/.venv/Scripts on PATH
  after the system Python alias failed. From backend, after formatting and fixes:
  - `ruff check .` returned `All checks passed!`.
  - `ruff format --check .` returned `40 files already formatted`.
  - `mypy app tests` returned `Success: no issues found in 36 source files`.
  - `pytest -m "not postgres" -q --basetemp=.pytest_cache/be005c --tb=short`
    returned `55 passed, 49 deselected, 1 warning in 2.74s`. Starlette warns
    that httpx with TestClient is deprecated. The initial default temp directory
    gave PermissionError in four tests, resolved with fresh workspace basetemps.
  - `alembic history` showed base -> 0001 -> 0002 -> 0003 (head).
    `alembic upgrade 0002:head --sql` emitted the scoped table, key, index,
    retention columns and checks, version update and COMMIT.
  - At root, `git diff --check` was clean and
    `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`
    returned `ok: 20 task card(s) valid`.
- **Tests not run and why:** No network, PostgreSQL, online alembic check,
  Compose or live runs in the headless offline owner step.
- **Mocked / incomplete / unverified behavior:** Synthetic HTTP and SQLite tests.
  Live prices, Reddit response shape, ordering and coverage and Instagram totals
  remain unverified here. The deletion operation accepts a confirmed record ID.
  Evidence stores references only, with no dependent excerpt copies.
- **Deviations from the approved plan:** No scope change. Seed logic lives in
  repositories/seed.py behind app.seed. Compose explicitly passes worker settings.
  All three pricing settings must be positive per Actor. For Actors with no
  listed start charge, example start allowances are conservative buffers only.
- **Follow-up work:** Claude to review and verify PostgreSQL upgrade from 0002,
  alembic check, PostgreSQL tests, Compose and authorized smoke costs.
- **Docs updated:** README, DATABASE, ARCHITECTURE, ROADMAP and Instagram,
  TikTok and Reddit source notes. `python scripts/check_docs.py` returned
  `docs lint: ok (29 files checked)`.
- **Sanitization:** `python scripts/sanitize.py --all` returned `sanitize: ok`.
  No allow markers added.

### Round 1 changes, Codex, 2026-12-15

- Applied D-012 in the providers, collection service and repositories, model,
  worker configuration (.env.example and docker-compose.yml) and synthetic
  collection tests. Instagram now runs hashtag posts and details independently.
  TikTok remains available. Ten social series remain. Seed disables any legacy
  Reddit source without creating one. Retention still covers historical records.
- Seed folds NFKD names to ASCII and repairs matching legacy defaults only.
  Tests cover fresh and repeated seeds, preserved overrides, disabled legacy
  rows, exact source health, payloads, costs and snapshots.
- Migration deviation for Claude to review. Section 5 confirms 0003 was applied
  locally. AGENTS.md forbids editing applied revisions, so the new
  backend/alembic/versions/0004_retire_profiles.py removes the check and column.
  No database was modified here. The downgrade restores the schema only.
- Docs updated in README, ARCHITECTURE, DATABASE and the Instagram source note.
  DOC-007 files were untouched.
- With backend/.venv/Scripts on PATH, from backend:
  - `ruff check .` returned `All checks passed!`.
  - `ruff format --check .` returned `41 files already formatted`.
  - `mypy app tests` returned `Success: no issues found in 36 source files`.
  - `pytest -m "not postgres" -q --basetemp=.pytest_cache/be005r2 --tb=short`
    returned `1 failed, 55 passed, 50 deselected, 1 warning in 2.92s`.
    test_slice_and_gates expected an extra never_run source. Updated the
    assertion to check each remaining source by name and health.
  - `pytest -m "not postgres" -q --basetemp=.pytest_cache/be005r2b --tb=short`
    returned `56 passed, 50 deselected, 1 warning in 2.82s` (Starlette httpx
    TestClient deprecation).
  - `alembic history` showed base through 0004 (head).
    `alembic upgrade 0002:head --sql` emitted 0003, removal of ck_social_brand
    and instagram_profile, version 0004 and COMMIT.
- At root, `python scripts/check_docs.py` returned `docs lint: ok (29 files checked)`.
  `python scripts/sanitize.py --all` returned `sanitize: ok`.
- Offline only. Claude to verify PostgreSQL upgrade, alembic check, full tests
  and Compose. No live requests or spend.

## 5. Review (written by reviewer: claude)

**Round 1: Claude, 2026-12-15.**

- **What was inspected:**
  - `providers/social.py` (inputs, minimization, excerpt stripping, ID-only links,
    hidden-count quality).
  - The per-Actor `ceiling` with the TikTok $0.50 floor.
  - Migration 0003, `redact` and `reconcile`.
- **Re-run:**
  - From `backend`: ruff, mypy, and **full pytest including PostgreSQL: 104 passed**.
  - From the root:
    - Compose build, `alembic upgrade head` (0002 → 0003) and `alembic check`: clean.
    - Seed run twice: idempotent.
    - Dry-runs for `apify_instagram` and `apify_tiktok` on dior-jeans:
      `live_disabled`, with 0 runs written.
    - `reconcile` and `redact` on an empty database: 0 each.
    - `/sources` lists all sources.
- **The implementation is sound.** The changes below come from the owner's
  **D-012** (2026-12-15), plus one bug.
- **Findings (blocking):**
  1. **Scope change, D-012: remove Reddit.**
     - Delete the `apify_reddit` adapter, inputs, metrics, settings, pricing, fixtures
       and tests.
     - The seed must not create `apify_reddit`. If a row already exists, set
       `enabled=false`; this is idempotent and covers existing local databases.
  2. **Scope change, D-012: remove the reel scraper.**
     - Delete `ig_reels` and its inputs, the `instagram_reel_plays_sum` metric,
       settings, pricing, fixtures and tests.
     - Drop `instagram_profile` from `entity_social_settings`, the seed and the
       allowlist. Edit 0003 in place, since it is unmerged.
     - Instagram is now `ig_posts` + `ig_details`.
  3. **Bug: hashtags keep diacritics.** The seed produced `commedesgarçons`,
     `hermès`, `stüssy`, `enfantsrichesdéprimés`, `azzedinealaïa` and
     `gianfrancoferré`.
     - Fold to ASCII (NFKD, then drop combining marks) before stripping
       non-alphanumerics, for example `commedesgarcons`.
     - Add a test. Existing settings rows from the old default should be corrected on
       re-seed only where they still equal the old default, so owner overrides are
       preserved.
  4. **Docs:**
     - In `apify-instagram.md`, remove the reel scraper from the Actors, metrics and
       allowlist.
     - Update README, ARCHITECTURE, DATABASE and `.env.example` wherever they mention
       Reddit, reels or `instagram_profile`.
     - DOC-007 already updated DECISIONS (D-012), DATA_POLICY, PRODUCT, ROADMAP and
       the Reddit note. Do not re-edit those.
- **Non-blocking:**
  - An empty sample (0 items) gives `unknown` for counts. That is acceptable for now:
    it is conservative, and M4 can revisit it.
- **Decision:** changes_requested.

**Round 2: Claude, 2026-12-15.**

- **Inspected:**
  - Reddit and the reel scraper are removed. Reddit is disabled by the seed.
  - Migration 0004 retires `instagram_profile`. Adding a new migration instead of
    editing an applied 0003 is correct.
  - Hashtags are folded to ASCII.
- **Re-run:**
  - ruff and mypy: clean. **Full pytest, including PostgreSQL: 106 passed.**
  - Compose: `alembic upgrade head` to 0004, `alembic check` clean, seed run twice.
  - Dry-runs: `ig_posts` and `ig_details`; `tiktok`.
  - `/sources`: Reddit disabled. No hashtag has non-ASCII characters.
- **Live smoke run through the app** (owner-approved free-plan verification):
  - `collect apify_instagram dior-jeans` succeeded with 3 and 1 observations, and
    `collect apify_tiktok dior-jeans` succeeded with 6.
  - The 40 source records hold only allowlisted counts. Every record has an
    excerpt, and the 20 Instagram records have ID-built links.
  - The hashtag total of 0 was stored as `unknown`, and one hidden like gave a
    `partial` likes sum.
- **Finding, non-blocking (follow-up BE-006):**
  - All three social runs kept their ceilings: $0.063, $0.0191 and $0.50, because
    billing still lagged at the re-read.
  - The Apify charges are actually $0.052, $0.0027 and $0.075.
  - A deferred re-settlement is needed, or a $0.50 TikTok reservation holds half of a
    $1 budget for the rest of the month.
- **Acceptance criteria 1–8:** pass.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15. M3b is verified offline, on PostgreSQL and Compose, and live through the app.
