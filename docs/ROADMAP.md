# Roadmap

> **Status:** Active · Last reviewed: 2026-12-19 (D-018). Only verified work is marked
> done. Phase definitions are in [SPECIFICATION.md](SPECIFICATION.md) §17.

**Goal:** a local, single-owner MVP first ([MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md),
D-007, D-008), designed so it can grow into a SaaS product. We build in **vertical
slices**, each working end to end, rather than layer by layer.

## Foundation phases (done)

| Phase | Outcome | Status |
|---|---|---|
| 0A | Claude ↔ Codex coordination: skill, queue, dispatch, delegated authority | **Done** 2026-12-13 |
| 0B | Repository audit, agent instructions, focused docs | **Done** 2026-12-13 |
| 0C | MVP design adopted (D-007), docs lint, design system approved (D-008) | **Done** 2026-12-14 |
| 0D | API contracts v1 agreed; DATABASE.md v3 | **Done** 2026-12-14 |
| 0E | This milestone plan, and the first slice proposal | **Done** 2026-12-14. Approved (D-009) |

## Milestones

Every milestone shares one definition of done:

- the acceptance criteria pass, verified by the reviewer agent re-running the tests;
- the docs are updated, and `scripts/check_docs.py` passes;
- the task is closed;
- the dev log has an entry.

### M1: Backend foundation and catalog *(Codex owns; Claude reviews)*: **done** 2026-12-14 (BE-001)

- **Outcome:** the backend runs locally and stores and serves the catalog.
- **Deliverables:**
  - `docker-compose.yml`: PostgreSQL with a persistent volume, plus the api.
  - The FastAPI app skeleton, with configuration read from the environment.
  - An Alembic baseline creating the slice tables from DATABASE.md v3:
    - `users`, `workspaces`, `workspace_members`;
    - `entities`, `entity_aliases`, `entity_relationships`;
    - `keywords`, `keyword_aliases`, `keyword_entity_links`;
    - `data_sources`, `ingestion_runs`, `source_records`, `observations`, `trend_scores`.
  - An idempotent seed script: the owner, the default workspace, and the
    specification §3.1 seed designers with `origin = seed`.
  - Endpoints: `GET /health`, `GET/POST /entities`, `GET/PATCH /entities/{id}`,
    `POST /entities/{id}/aliases`, `POST /entities/{id}/keywords`.
- **Depends on:** nothing. **No owner action needed:** Docker and Python are installed.
- **Acceptance:**
  - Migrations run on an empty database.
  - The seed is safe to run twice.
  - The endpoints match API_CONTRACTS v1, including the error envelope, keyset
    pagination, and a 409 on a duplicate or alias match.
  - A two-workspace isolation test passes.
- **Tests:** pytest covering endpoints, constraints, and seed idempotency; Ruff; a type
  check; migration up-from-empty.
- **Risks:** Codex's sandbox has no network access, so Claude runs dependency installs
  and Docker commands; Codex writes the code and tests.

### M2: Frontend shell and catalog UI *(Claude owns; Codex reviews the API integration)*: **done** 2026-12-14 (FE-002)

- **Outcome:** a browser UI for browsing and adding entities against the real API.
- **Deliverables:**
  - A Next.js app with the design tokens, masthead, and nav.
  - Types generated from the OpenAPI schema, and a typed API client.
  - The Catalog page (list and Add entity, W6) and the Profile page (detail, aliases,
    keywords, monitoring toggle).
  - Every loading, empty, and error state, plus the fixture-mode stamp.
- **Depends on:** M1.
- **Acceptance:**
  - Creating a new test entity with aliases and keywords works end to end.
  - Adding keywords to the **seeded** Undercover profile works.
  - Re-creating "Undercover" shows the duplicate-name 409 clearly, with its match.
  - The type check, ESLint, and component tests pass.
  - Every view is keyboard-navigable.

  The UI favors function over polish (D-008).

### M3: Collection through Apify, with observations *(Codex owns; Claude reviews)*: in progress (D-011)

Sources (D-011, D-012): **Google Trends, Instagram and TikTok**, collected through Apify
Actors for local research only. It is split into two reviewable halves.

**M3a: collection framework and search interest.** Done: verified offline (BE-003, BE-004) and with one live Dior Jeans backfill on 2026-12-15.

- **Deliverables:**
  - The provider adapter interface and registry.
  - A generic **Apify adapter**: start an Actor run, poll it, read the dataset, and
    record its cost from run stats. Per-run `maxItems`, and a **monthly budget guard**
    (`APIFY_MONTHLY_BUDGET_USD`): collection stops and the source is marked
    rate-limited when the budget is reached.
  - A worker process (APScheduler).
  - Append-only ingestion runs, source records, and observations.
  - **Google Trends via Apify**, plus a **disabled CSV fallback importer** for the owner's 5-year
    exports already in `data/imports/trends_csv/`.
  - Related queries become discovery candidates. This needs a migration adding
    `keyword_discoveries` and `discovery_evidence`.
  - `GET /sources` and `GET /entities/{id}/observations`.
- **Mapping rules** (from the source notes):
  - one run or export is one comparison group;
  - an entity's aliases are fetched together;
  - `hasData=false` or a `0` becomes insufficient;
  - partial flags apply only to numeric values. Follow [aggregate quality](data-sources/apify-google-trends.md)
    for alias sums. All missing gives NULL/insufficient. Some missing gives a partial
    numeric subtotal with component coverage in `metadata_json`;
  - intraday data is aggregated to daily;
  - the **entity-level series is the sum of all the entity's terms in one comparison
    group** (an alias sum, which is valid because they share a scale). The owner's
    5-year data showed interest is split across aliases ("ysl" dominates and "saint
    laurent paris" is about 0). Each term is also kept as a keyword-level series.
- **Spend safety** (the Apify free plan is $5 a month):
  - live Actor calls only when `APIFY_LIVE=true` (default **false**);
  - the scheduler is off unless `WORKER_SCHEDULE_ENABLED=true`;
  - `APIFY_MONTHLY_BUDGET_USD` defaults to **1.00**;
  - Reserve each run's ceiling atomically before dispatch. Compute it from
    `maxItems` times the configured item price plus a platform margin. Admit only if
    month-to-date actual spend plus outstanding reservations plus this ceiling
    fits the budget. Count each queued, running or unknown-cost run once at its
    ceiling until reported cost replaces it. Record refusals as `skipped` with a reason.
  - only entities with `monitoring = true` are collected, and the seed sets this only
    for the slice entities.
- **History (D-013, D-014):** refreshes use `today 1-m` at daily resolution
  in the same cycle as social collection. Each entity's initial Trends pull
  uses `customTimeRange` for 15 months of weekly history. Seasonal context remains
  unavailable until 13 months of history exist. The CSV
  importer is built, but `trends_csv` stays disabled until the owner approves its note.
- **Slice entities:** Saint Laurent (its seeded aliases) and **Dior Jeans**, a new
  `garment` entity under Dior with the aliases "Dior Denim" and "Dior Denim Jeans".

**M3b: social sources.** Done (BE-005, BE-006). Google Trends, Instagram (hashtag
posts and details) and TikTok are verified offline, on PostgreSQL and Compose, and live
through the app on 2026-12-15. Reddit and the reel scraper are removed (D-012).
Snapshots default to every 14 days, with one search per entity. Costs settle to final Apify
charges (`reconcile`).

- **Deliverables:** Instagram (hashtag `postsCount` snapshots, plus sampled hashtag
  posts) and TikTok (sampled videos per query), with the metrics from their source
  notes. **Data
  minimization:** no author identities and no comment text; caption excerpts only,
  redacted 90 days after original collection even for evidence, or immediately on
  confirmed provider deletion. M3b adds redaction time and deletion status, applies
  source-specific metadata allowlists and builds handle-free links from IDs.

**Both halves:**

- **Depends on:** M1. Real runs also need the owner's Apify token and spend limit (O6).
  Everything else is built and tested against **labelled fixture outputs** of the
  Actors' documented shape.
- **Acceptance:**
  - A run stores dated observations with full provenance and its cost.
  - Re-running creates no duplicates.
  - A failed Actor run, or a reached budget, is recorded without crashing the api.
  - The series identity rules hold.
  - Tests cover `hasData`/`isPartial`/0 handling, hidden counts (−1 → unknown), the
    absence of author fields, and the budget guard.
  - One real smoke run per source once O6 is done.

### M4: Scoring v0 *(Codex owns; Claude reviews the product meaning)*

- **Outcome:** explainable popularity, velocity, acceleration, and confidence scores
  from real observations. Per D-014 the headline momentum is **the last 14 days vs the previous 14 days**,
  with the 30-day level, a 7-day early warning, and year-over-year seasonality as
  context (D-013). Each biweekly cycle ends with a ranked "what's moving now" report. Each score
  carries its **drivers**: the recent posts, videos and rising searches behind it,
  shown like related news on a stock page.
- **Deliverables:**
  - [SCORING.md](SCORING.md), the methodology: windows, normalization, minimum
    observations, the `insufficient_data` rule, confidence and its bands, label
    thresholds, the score version, and **seasonality (D-010)**: momentum vs
    year-over-year level vs seasonally adjusted momentum. Rising momentum below last
    year's level is still a trend, labelled with that context.
  - The cycle and offline scoring job write `trend_scores`. BE-009 is under review.
    Live validation and PostgreSQL checks remain with Claude.
  - `GET /reports/moving-now` and `GET /trends/{entity_id}/evidence`.
  - `GET /trends` and `GET /trends/{entity_id}`, with the API §4 selection rules.
  - `GET /dashboard/overview`, with the slice fields (lead, most_accelerated, sources)
    and the API §5 defaults for deferred fields (`null` scalars, `[]` lists).
- **Depends on:** M3, because it needs history.
- **Acceptance:** the unit tests cover zero baselines, missing signals, outliers, stale
  data, and insufficient observations. Results are deterministic and re-runnable.
  Explanations name the missing components.

### M5: Slice UI. **The first vertical slice is complete here.** *(Claude owns; Codex reviews the integration)*: implemented and accepted (FE-004, 2026-12-16); owner walkthrough done, reworked per D-016 (FE-005)

- **Outcome:** the owner opens the app and sees a real, explained trend for one designer.
- **Deliverables:**
  - The Index page (trend table).
  - The Dossier page (scores, per-family signal charts, method notes, freshness).
  - The Briefing page (slice fields only).
  - The Sources page.
  - Everything wired to the live API.
- **Depends on:** M2, M4. **Acceptance:** the [MVP success criteria](PRODUCT.md) that
  apply to one source are demonstrated:
  - dated observations;
  - a historical chart;
  - an explained score from real data;
  - filtering;
  - a failed provider shown without breaking the app;
  - the app runs from the docs.

  The owner then gets a manual walkthrough.

### Later milestones (planned when reached)

| Milestone | Outcome | Gates |
|---|---|---|
| M6 Discovery (OpenAI-assisted, D-017) | **Smart alias and keyword research** (D-010, raised priority), expanded by D-012 to item categories, learned named items, and **creative directors with dated, source-verified tenures** across all seeded designers. **Discovery-first (D-014):** collection starts from seeds only, and brand × item candidates are extracted from posts and rising searches, then promoted through review. Design: [DISCOVERY.md](DISCOVERY.md) (radar, focus and deep-dive tiers). Plus AI-assisted designer discovery with a review queue | Owner action O5 (an AI key, paid) |
| M6b Plan-driven collection | Collect from planned searches by tier (radar, focus, deep dive); retire queries that keep returning nothing; niche lead trigger once validated (DISCOVERY §8) | O5 credits; Apify budget; the open decisions below |
| M7 Watchlists, alerts and personalised feed | Watch, in-app alerts; a private ranking of shared results (preferences never shared) | n/a |
| M8 More sources | A second and third source, one at a time | Owner approval of each provider |
| M9 Hardening and SaaS readiness | Authentication, deployment, backups, CI, rate limits | Escalated: release, security, cost |
| Sourcing engine (**parked**) | Witch Hunt and Auto Sourcer on shared, expiring inventory ([SOURCING.md](SOURCING.md)); two engines, one knowledge layer ([ARCHITECTURE.md](ARCHITECTURE.md) §11) | Owner: unpark after the trend board works; marketplace rights, budgets and retention |

**Owner decisions from DOC-012** (resolved in D-018 except where noted):

1. Radar searches run automatically within the caps: **yes** (D-018).
2. Whether the niche sample's matched share becomes a scored social signal: **open** (DISCOVERY §8).
3. Embedding model: English and Japanese only (D-018). The local multilingual E5 is recommended; adoption awaits confirmation (P4).
4. Sourcing, when unparked: every Apify-reachable marketplace, after a per-source terms review; the Apify Starter plan ($19 a month) for testing; a 48-hour batch cache served in segments (D-018).

## First slice: proposal for owner approval

- **Entities (D-010):** **Saint Laurent**, tracked through "saint laurent paris" and its
  aliases, and **Dior**, tracked through the garment term "dior jeans". The owner has
  supplied 30-day, 7-day and 5-year exports (O0). Year-over-year context now comes from
  the 15-month Apify pull (D-013).
- **First provider: two options.**

| | **A. Google Trends manual CSV import** (recommended) | B. Editorial RSS feeds |
|---|---|---|
| What you do | Export a CSV from trends.google.com for the seed keywords (5-year, worldwide) and drop it in a local import folder. Re-export to refresh | Name 2–4 fashion publications. Claude checks each feed's terms in source notes |
| Keys needed | **None** | None |
| Signal | Search interest (a relative index, labelled `manual_import`) | Editorial attention (mention counts) |
| History on day one | **Yes, when the export includes the entity's primary term:** weekly history for context and daily refreshes for momentum | No: it builds up from the first run, so scores read "insufficient data" for weeks |
| Automation | Manual refresh (this is the trade-off) | Fully scheduled |
| Later | The Trends API (owner action O1) replaces the CSV with the same signal family | It stays as a second source in M8 |

**Current slice:** approved Apify Trends daily refreshes provide momentum.
Manual CSV remains disabled pending approval.

## Approval

**Approved 2026-12-14 (D-009).** The owner approved:

1. the milestone order M1 → M5;
2. ~~Undercover as the slice entity~~: superseded by **D-010** (Saint Laurent and Dior jeans);
3. **selecting provider A** for the slice. This is a choice, not an authorization: it is
   authorized at M3 through the DATA_POLICY §2 process (source note, your approval, a
   dated register entry);
4. starting **M1**, which needs no owner action, through the first handoff `BE-001`
   (`docs/HANDOFFS/BE-001-*`).

## Owner actions

These are things only the owner can do: accounts, applications, keys, spending. Claude
flags each one when it becomes needed. Never paste keys into chat or files: put them in
your local `.env` using the variable names shown.

| # | Action | Needed by | Cost | Env var(s) |
|---|---|---|---|---|
| O0 | Google Trends 5-year exports | **Done** 2026-12-15 (disabled fallback pending approval, initial backfill via Apify) | Free | `data/imports/trends_csv/` |
| **O6** | **Create an Apify account, choose a plan, set a monthly spend limit in the Apify console, and put the API token in `.env`** | **M3a real runs** (development can start without it) | About $18-54/month before extras at full scale. Reserve free credit for verification | `APIFY_API_TOKEN`, `APIFY_MONTHLY_BUDGET_USD` |
| **O5** | **OpenAI API key (D-017): create a key, set a monthly spend limit in the OpenAI dashboard, put both in `.env`** | **M6: the LLM-assisted search planner** | Paid; the cap is your choice | `OPENAI_API_KEY`, `OPENAI_MONTHLY_BUDGET_USD` |
| ~~O1, O2, O4~~ | ~~Google Trends API, Reddit app, YouTube key~~ | Not needed (D-011: Apify instead) | n/a | n/a |

**Apify cost estimate (slice: 2 entities, one query each).** These use the free-tier
prices measured on 2026-12-15 (DOC-006):

| Source | Per collection, both entities |
|---|---|
| Instagram: 20 hashtag posts at $0.0026, plus 1 details result at $0.0027 | about $0.11 |
| TikTok: 20 videos at $0.0037, plus a $0.001 start | about $0.15 |
| Trends refresh | about $0.012 per cycle |

Social collection costs about $0.26 per cycle. **Biweekly** (the default)
comes to about **$0.60 a month** for social plus about $0.03 for Trends,
which fits the free plan ($5 a month). **Daily**
comes to about $8 a month, which needs the **Starter plan** ($19 a month, including $19
of usage). TikTok runs also reserve a $0.50 minimum cap each until they settle, so set
`APIFY_MONTHLY_BUDGET_USD` to at least about $2. The in-app budget guard stops collection
at your cap.
