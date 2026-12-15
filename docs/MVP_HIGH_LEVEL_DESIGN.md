# Archive Ticker: MVP High-Level Design

> **Status:** Adopted with reconciliation (decision D-007) · Last reviewed: 2026-12-14 (DOC-002). Authored by the owner. Where this differs from [SPECIFICATION.md](SPECIFICATION.md), D-007 states which wins. Scope: a local, personal MVP. The end goal is a SaaS product.

## Objective
Identify emerging fashion entities, measure their momentum and expose supporting evidence in a stock-market-inspired dashboard.

## Functional requirements
1. Collect fashion data from multiple authorized sources on a schedule.
2. Monitor user-added designers, garments, collections, aesthetics and keywords.
3. Discover new entities and keywords from targeted and broad fashion coverage.
4. Calculate historical popularity, velocity, acceleration and confidence.
5. Display ranked trends, historical charts, filters and supporting evidence.

## Non-functional requirements
Data integrity and reproducibility; responsive API and dashboard; graceful provider failure; extensible provider adapters; controlled collection and AI costs. Basic security and provider compliance are mandatory. Preliminary targets: 500 keywords, 2–3 initial sources, 1–5 concurrent users, API p95 under 500 ms, dashboard under 2 seconds, collection every 6–24 hours and daily scoring. Validate these assumptions against actual workloads.

## Architecture
A modular monolith with a separate scheduled Python worker. The API and worker share a Python codebase and PostgreSQL database, but run as separate processes. Logical modules are not independently deployed microservices.

```mermaid
flowchart LR
    U[User / Browser] <-->|Interaction| F[Next.js / React / TypeScript / Recharts]
    F <-->|REST / JSON| A
    subgraph A[FastAPI backend]
      E[Entity service]
      T[Trend service]
      D[Discovery service]
      S[Source service]
    end
    A <-->|SQLAlchemy / read-write| DB[(PostgreSQL)]
    subgraph W[Python background worker]
      J[APScheduler] --> I[Ingestion engine]
      I --> P[Processing engine]
      J --> X[Discovery engine]
      J --> N[Analytics engine / Pandas]
    end
    DB -->|Active entities and keywords| I
    P -->|Observations and permitted evidence| DB
    DB <-->|Evidence / candidates| X
    DB <-->|History / scores| N
    I <-->|Start runs / retrieve results| AP[Apify Actors and datasets]
    I <-->|Requests / responses| API[Authorized direct APIs and feeds]
    X <-->|Structured extraction / classification| L[External LLM API]
    AP <-->|Permitted collection| SRC[Social platforms / marketplaces / search data]
```

## Component responsibilities
| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js, React, TypeScript, Recharts | Dashboard, trend ranking, charts, entity management, discovery review |
| Backend | FastAPI, SQLAlchemy | REST endpoints, validation, database access, business rules |
| Database | PostgreSQL, Alembic | Relational persistence, constraints, migrations; JSONB for permitted provider-specific metadata |
| Scheduler | APScheduler inside worker | Trigger internal jobs, not public API endpoints |
| Ingestion | Python, HTTPX, provider adapters, Apify | Targeted and broad collection; initiate Actor runs and retrieve results; direct APIs where appropriate |
| Processing | Python | Validate, normalize, deduplicate, match entities, preserve timestamps and provenance |
| Discovery | Rules + external LLM API | Extract candidates, expand keywords, classify, validate evidence, store pending discoveries |
| Analytics | Python, Pandas | Aggregate historical signals, calculate and persist reproducible scores |
| Deployment | Docker Compose | Frontend, API, worker, PostgreSQL with persistent volume |

## Core entities
- FashionEntity: designer, garment, collection or aesthetic; optional parent relationship.
- Keyword: search term; many-to-many association with fashion entities.
- DataSource: provider configuration/status and freshness.
- Observation: entity/source/keyword where applicable, metric type, value, measurement window, collection timestamp and evidence reference.
- TrendScore: entity, time window, popularity, velocity, acceleration, confidence, calculation timestamp and algorithm version.
- Discovery: candidate entity or keyword, supporting evidence, status and discovery timestamp.

Supporting tables: entity-keyword links, aliases, source records and ingestion runs. Preserve historical observations; use unique constraints and idempotent writes. Keep metric units distinct; missing data is not zero. PostgreSQL is selected for foreign keys, transactions, analytical joins and JSONB flexibility. No separate NoSQL database required.

## Core REST API
Base path `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| POST | /entities | Create monitored entity and initial keywords |
| GET | /entities | List monitored entities |
| GET | /entities/{id} | Entity details |
| PATCH | /entities/{id} | Update or deactivate entity |
| POST | /entities/{id}/keywords | Add keyword |
| GET | /entities/{id}/observations | Historical evidence and measurements |
| GET | /trends | Ranked, filtered, paginated trends |
| GET | /trends/{entity_id} | Score details and historical series |
| GET | /discoveries | List candidates, filter by status |
| PATCH | /discoveries/{id} | Approve or reject candidate |
| GET | /sources | Source status and freshness |

Operational endpoint: `GET /health`. Collection and scoring are internal jobs, not frontend-triggered endpoints. Final response schemas, score periods and pagination contracts require agreement before implementation.

## Execution workflows
### Scheduled ingestion
1. APScheduler triggers a collection job. Worker loads enabled sources and active keywords from PostgreSQL.
2. Provider adapters request targeted data and broader fashion coverage. For Apify, start an Actor run, track completion and retrieve permitted dataset results.
3. Validate, normalize, deduplicate and match records to entities where possible. Retain permitted source evidence for discovery, including unmatched candidates.
4. Persist observations and evidence; record job status, failures and freshness.
5. Discovery and analytics jobs consume committed data, not incomplete runs.

### Discovery feedback loop
1. Read targeted and broad source evidence.
2. Use rules and structured LLM output to identify candidate designers, garments, collections, aesthetics and keywords.
3. Validate relevance, aliases, duplicates and evidence. AI cannot invent measurements.
4. Store pending candidates. Frontend retrieves them through FastAPI.
5. User approves or rejects. Approval transaction creates or updates the entity and keyword links; next scheduled run monitors them.

### Trend analytics
Read historical observations, aggregate comparable time windows, normalize each signal appropriately and compute popularity, velocity, acceleration and confidence using versioned deterministic formulas. Store score history and evidence references. Show insufficient data when appropriate. Formula, weights and confidence calibration remain to be designed and tested; confidence is not a probability unless calibrated.

### User request path
Browser → Next.js → FastAPI → PostgreSQL → JSON response → dashboard. Read precomputed scores; no live scraping, LLM calls or expensive recalculation on ordinary dashboard requests. New monitored entities are saved immediately and picked up by the next worker run.

## Reliability and deployment
Run one scheduler instance initially; prevent overlapping duplicate jobs, record run state, use bounded retries/backoff and recover eligible incomplete runs. Provider failures must not block other sources; show stale data and timestamps. LLM failure defers discovery, not ingestion or statistical scoring. Use persistent DB volume, backups, migrations, environment secrets, restricted database access and appropriate authentication before public exposure. Local ports: frontend 3000, API 8000, DB 5432 (internal by default). Hosted deployment options remain undecided.

## Scope and open decisions
Candidate providers: Apify Actors, Reddit, TikTok, Instagram, marketplaces, Google Trends and fashion RSS. Start with 2–3 verified sources. Access, costs, quotas, retention, commercial rights, historical coverage and data quality have not been verified. Apify is an optional collection mechanism, not the sole provider or analytics engine. No unauthorized collection. No Redis, Kafka, Kubernetes, vector database, advanced forecasting, billing, multi-tenant workspaces or real-time streaming for MVP.

## Claude workflow handoff
Read this document alongside the existing project README and agent coordination instructions. Preserve existing repository work. Establish or verify the Claude/Codex handoff skill before implementation. Claude owns architecture coordination, frontend and API contracts; Codex owns backend, ingestion, persistence, analytics and backend tests. Review the actual repository, identify conflicts with this proposed design, validate provider feasibility and record decisions. Next deliverables: detailed relational schema, API contracts, ingestion design, discovery design and scoring specification. Propose a bounded first vertical slice (one entity, one authorized provider, persisted observations, score and dashboard) for owner approval before broad implementation. Do not silently expand MVP scope or treat unverified integrations as available.
