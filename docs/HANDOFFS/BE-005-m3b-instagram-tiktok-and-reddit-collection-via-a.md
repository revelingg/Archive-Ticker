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
