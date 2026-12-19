# Architecture

> **Status:** M4 and KB-1 backend + M5 slice frontend · Last reviewed: 2026-12-19 (BE-017). Compose runs
> PostgreSQL and the catalog API; the frontend runs as a local Node app. The worker runs separately with scheduling off by default. This document condenses
> [SPECIFICATION.md](SPECIFICATION.md) §8, §12, and §24, and the owner's
> [MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md) as reconciled in D-007. The backend sections are
> drafted by Claude and must be reviewed by Codex (specification §16.3).

## 1. Shape: a modular monolith

There is one backend codebase with clear internal modules, one PostgreSQL database,
one web frontend, and one background worker process. There are no microservices, no
message broker, and no Kubernetes (specification §1.2, §2.2). Redis or Celery are
added **only** when retries, concurrency, or load justify them; that would be an
escalated architectural decision.

```mermaid
flowchart TB
  subgraph Ext[External sources: authorized access only]
    S1[Search interest] --- S2[Discussion] --- S3[Video] --- S4[Editorial RSS] --- S5[Marketplaces]
  end
  subgraph Worker[Worker process: scheduled jobs]
    A[Provider adapters<br/>via provider registry] --> R[(Raw source records<br/>+ ingestion runs)]
    R --> N[Normalize · validate · deduplicate]
    N --> E[Entity resolution<br/>+ mention extraction]
    E -->|known| O[(Observations<br/>append-only)]
    E -->|new| D[(Discovery candidates)]
    O --> T[Trend scoring<br/>popularity · velocity · acceleration<br/>confidence · labels]
    T --> AL[Alert evaluation]
  end
  subgraph API[API process: FastAPI /api/v1]
    RT[Routers] --> SV[Services] --> RP[Repositories]
  end
  DB[(PostgreSQL)]
  FE[Next.js frontend]
  Ext --> A
  R & O & D & T & AL --> DB
  RP --> DB
  FE -->|HTTPS JSON only| RT
```

## 2. Runtime processes

| Process | Technology | Responsibility | Talks to |
|---|---|---|---|
| **frontend** | Next.js 16 App Router (Cache Components), React 19, TypeScript, Tailwind 4, Recharts (from M5) | Rendering and navigation. Server components read the API server-side, and server actions write to it, so the browser never calls the backend (no CORS). Types are generated from OpenAPI. Never collects data and never computes authoritative scores | API only (`API_BASE_URL`, server-side) |
| **api** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x | Workspace scoping, business rules (authentication deferred in the local MVP, D-007), and read/write through services and repositories. OpenAPI docs | PostgreSQL |
| **worker** | Same Python codebase. APScheduler inside the worker (D-007); one scheduler instance; overlapping duplicate jobs are prevented | Collection, normalization, classification, discovery, scoring, alerts, and provider health. Independent of the web app being open | PostgreSQL, external providers, AI provider |
| **db** | PostgreSQL: Docker Compose locally, managed in production | The system of record, including job state | n/a |

The api and worker share models and services but run as **separate processes**, so
a slow collection never blocks a web request (specification §8.1).

## 3. Backend modules under `backend/app/`

M1 implements the first six modules. The FastAPI entry point is `app.main:app`.
A FastAPI dependency resolves the active seeded owner and default workspace by
email, workspace name and owner membership in the request transaction. It requires
exactly one match and passes both IDs to the catalog repository. Catalog writes lock the workspace row until commit so concurrent
name, alias and keyword checks see the preceding write. The seed runs separately
with `python -m app.seed`. M3a adds `app.providers`, the collection service,
and `app.worker`. Scoring uses the score job, scoring functions and score read services with the scores repository. Intelligence remains planned. The CLI and opt-in scheduler share
one collection path. With `WORKER_SCHEDULE_ENABLED=true`, one job reconciles charges,
refreshes all monitored Trends targets, then scores committed observations.
The offline `python -m app.worker score` command uses the same workspace lock and
[scoring rules](SCORING.md). Catalog, trends, dashboard and report routes read
stored scores. Evidence reads resolve live references to honor deletions. The UTC
interval starts Monday 1970-01-05 at 04:00. `SOCIAL_SCHEDULE` selects 14 days
(`biweekly`, default), 7 days (`weekly`) or 1 day (`daily`).
Instagram hashtag posts and details each get independent admission and settlement. Admission
commits before launch. A short transaction stores the provider ID, then
persistence and settlement commit together after HTTP completes. Social
normalization discards personal fields before persistence. Daily redaction
expires excerpts at 90 days. Manual reconciliation and each scheduled collection
batch first retry reserved Apify charges on succeeded and failed runs with provider
IDs. The worker reads run metadata and dataset item counts outside transactions,
then rechecks the reservation under the admission lock. Confirmed charges replace
the ceiling and clear the reservation. Billing lag retains the ceiling and adds
one `settlement_pending` warning after 24 hours from completion. Failed metadata
reads leave completed rows unchanged. Reconciliation also recovers
still-running jobs older than 30 minutes. Neither step dispatches or ingests. The API reads
stored entity-level observations and derives source health without provider calls.

| Module | Responsibility | Must not |
|---|---|---|
| `api/routes` | HTTP endpoints, parsing, status codes | Hold business logic, SQL, AI, or scraping code |
| `schemas` | Pydantic request and response models | |
| `services` | Business operations: trend queries, discovery review, watchlists | |
| `repositories` | Database queries. **Every workspace-owned query is scoped here** | Trust a workspace ID from the browser without checking membership |
| `models` | SQLAlchemy mappings (see [DATABASE.md](DATABASE.md)) | |
| `core` | Settings, authentication, logging, errors | Print or log secrets |
| `providers` | One adapter per source behind a common typed contract (`health_check`, `capabilities`, `collect`, `normalize`, `validate`) plus a registry | Enable a provider that [DATA_POLICY.md](DATA_POLICY.md) has not approved |
| `jobs` | Scheduled job definitions and the run lifecycle | Retry forever, or let one provider block the others |
| `intelligence` | Normalization, deduplication, entity matching, AI extraction, discovery | Create entities from unsupported AI guesses |
| `analytics` | Aggregation, momentum, versioned scoring, confidence, labels, alerts | Treat a missing source as zero |

## 4. Key boundaries and rules

1. **The frontend talks only to `/api/v1`.** No provider calls and no credentials in
   the browser.
2. **Provider specifics stop at the adapter.** Scoring code never imports a provider
   module. Adapters emit normalized records that carry the metric meaning
   (specification §4.3, §24.5).
3. **Observations are append-only.** Scores are recalculated from them and stored
   with a `score_version` (specification §6.2).
4. **AI is a service behind an interface.** Its output is schema-validated, linked to
   evidence IDs, cached by content hash and prompt version, and optional: ingestion
   continues if AI is down (specification §5).
5. **Workspace isolation is enforced in the backend from day one,** and proven by
   tests (specification §24.4).
6. **Configuration comes from environment variables** (`.env.example`). A missing
   optional provider key disables only that provider (specification §15).
7. **Jobs are idempotent** and recorded in `ingestion_runs`. They use timeouts,
   bounded retries with backoff, `Retry-After` handling, and a per-provider circuit
   breaker (specification §12.3).

## 5. Request path and jobs (D-007)

The local `app.kb` CLI takes the catalog workspace lock. `services.vault`
indexes curated notes before resolving claims and uses savepoints to isolate
invalid rows. `repositories.knowledge` scopes imports and reads. Catalog routes
call `services.knowledge` for entity detail and dated relationships using
`schemas.knowledge`. Requests read PostgreSQL only. The separate KB registry
does not enroll entities in monitoring. News and catalysts have storage only.

- Browser → Next.js → FastAPI → PostgreSQL → JSON. Ordinary requests read
  **precomputed** scores. There is no live collection, no LLM call, and no heavy
  recalculation per request.
- Collection, discovery, and scoring are **internal worker jobs**, never endpoints the
  frontend triggers. Discovery and analytics consume only committed data, never an
  incomplete run.
- When a provider fails, its data shows as stale with timestamps. When the LLM fails,
  discovery is deferred; ingestion and statistical scoring carry on.
- A new monitored entity is saved immediately and picked up by the next worker run.

## 6. Non-functional targets (preliminary, from the HLD)

| Target | Value |
|---|---|
| Scale | About 500 keywords, 2–3 initial sources, 1–5 concurrent users |
| API latency | p95 under 500 ms |
| Dashboard load | Under 2 s |
| Freshness | Collection every 14 days by default (D-014) |

These are assumptions, to be validated against real workloads.

## 7. API conventions (summary)

- REST under `/api/v1`, with OpenAPI generated by FastAPI.
- Paginated lists with server-side filtering and sorting.
- One consistent error envelope.
- Administrative ingestion endpoints are protected.

The exact contracts are agreed in Phase 0D, in [API_CONTRACTS.md](API_CONTRACTS.md).

## 8. Environments and deployment

| Environment | Shape | Status |
|---|---|---|
| Local (the MVP) | Docker Compose publishes the api (8000) and PostgreSQL 16 (5432, persistent volume) on 127.0.0.1. The frontend runs as a separate **local Node app** (`npm run dev` or `npm start` on 127.0.0.1:3000). It is not in Compose yet, and it calls the api server-side through `API_BASE_URL`. **No login** (D-007). `.env` comes from `.env.example` | The backend and the M5 slice frontend are running. The worker runs separately with scheduling off by default |
| CI | GitHub Actions: Ruff, pytest, type checks, ESLint and tsc, and the coordination tests | Planned |
| Production | Managed PostgreSQL, plus hosting that supports a long-running worker | **Deferred to Phase 7.** Paid and a release decision, so escalated |

## 9. Development tooling (exists today)

- Agent coordination: `.agents/skills/agent-coordination/`. See
  [AGENT_COORDINATION.md](AGENT_COORDINATION.md).
- Docs lint: `scripts/check_docs.py`, run by the `.githooks/pre-commit` hook.
- Sanitization: `scripts/sanitize.py` (tests: `scripts/test_sanitize.py`), run by the
  `.githooks/pre-commit` and `.githooks/pre-push` hooks.

Neither is part of the product runtime.

## 10. Open architecture questions

| # | Question | Class |
|---|---|---|
| A1 | ~~Scheduler choice~~ | Resolved: APScheduler (D-007) |
| A2 | Session cookies or bearer tokens for frontend → API authentication | Deferred: the local MVP has no login (D-007). Escalated before any non-local exposure |
| A3 | Shape of the provider adapter's Python interface | Routine (Codex, before the second provider) |
| A4 | ~~Generating frontend TypeScript types~~ | Resolved: generated from OpenAPI (API_CONTRACTS.md §7) |

## M6a search planning

The worker plan command runs services.plans with providers.planner and
repositories.plans. It commits a shared budget reservation before HTTP,
settles usage separately and stores validated proposals in one transaction.
Catalog routes read and review workspace proposals without contacting OpenAI.
Scheduled collection resolves approved radar inputs through repositories.radar and rechecks them at reservation. One-off collection retains explicit seed inputs.

## 11. Two engines, one knowledge layer (DOC-012)

The product has **two engines** over **one shared knowledge layer**. They answer different questions and must not
borrow each other's evidence:

```
          ┌──────────────────────────── shared PostgreSQL ────────────────────────────┐
          │ Fashion knowledge (durable): designers, people, dated tenures, aliases,   │
          │ seasons, items, product codes, cited claims (KB-1, D-015)                  │
          └───────────────▲──────────────────────────────────────────▲───────────────┘
                          │ facts, terms, tenures                     │ identification
   ┌──────────────────────┴───────────┐  emerging topics  ┌───────────┴────────────────────┐
   │ TREND ENGINE                     │ ────────────────► │ SOURCING ENGINE (parked)        │
   │ observations → scores → board    │                   │ listings → availability →       │
   │ "what is moving, and why"        │                   │ matching ("where to get it")    │
   └──────────────────────────────────┘                   └────────────┬────────────────────┘
                                                                        │
                                                        expiring inventory store (separate)
```

- **Evidence separation.** Demand comes only from search and social observations. Marketplace supply, asking
  prices and a listing disappearing **never** prove social momentum or a completed sale.
- **Durable versus expiring data.** Knowledge rows are cited and versioned. Inventory rows are temporary, refreshed
  and expire ([SOURCING.md](SOURCING.md)).
- **Customer copy.** It never shows internal claim IDs, unverified research leads or provider names (D-016).

| Experience | Engine | Status | Evidence |
|---|---|---|---|
| Trend board ("what's trending and why") | Trend | **Delivered** | FE-004 to FE-007 (board, detail, Google Trends chart); BE-009 and BE-011 scoring; D-016 |
| Fashion knowledge store | Shared | **Delivered** | BE-010 importer and store; about 8.5k cited claims imported |
| Search planner (seeds + KB → searches, with provenance and budget) | Trend | **Delivered offline; live pending** | BE-012 and BE-013; no live OpenAI plan yet (O5 credits) |
| Plan-driven collection (tiers: radar, focus, deep dive) | Trend | **Radar implemented offline** | Scheduled runs use Google Trends only. Social sampling runs separately (D-019). Focus and deep dive remain future work. |
| Weekly niche sample | Trend | Implemented offline | With WORKER_SCHEDULE_ENABLED and NICHE_ENABLED, app.worker runs services/niche.py Mondays at 01:00 UTC. repositories/niche.py admits each tag under the shared Apify lock and writes sampled shares. The offline score job uses comparable shares under [Scoring v1](SCORING.md). Page loads never launch collection. |
| Niche discovery trigger (archive-fashion sampling) | Trend | **Experimental** | Local prototype only; a lead generator, not a score ([DISCOVERY.md](DISCOVERY.md) §8) |
| Multilingual retrieval (lexical + vector) | Shared | **Experimental** | Local prototype (multilingual E5); model not adopted ([KNOWLEDGE_BASE.md](KNOWLEDGE_BASE.md) §7) |
| Witch Hunt (find a requested garment, optional size and price) | Sourcing | **Future, parked** | Owner decision of 2026-12-19: marketplace work waits for the trend board |
| Auto Sourcer (match emerging demand to inventory) | Both | **Future, parked** | Needs the sourcing engine and the trend engine's emerging topics |
| Personalised feed and alerts | Both | **Future (M7+)** | Ranks shared results privately; preferences are never shared |

**Verified M6 gaps,** staged as future tasks:

1. Focus and deep dive remain evidence-gated.
2. Candidate extraction and the review queue (DISCOVERY §5) aren't built.
3. There's no live OpenAI plan yet.

