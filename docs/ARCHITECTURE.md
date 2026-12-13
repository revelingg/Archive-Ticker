# Architecture

> **Status:** Draft v1 (Phase 0B, 2026-12-13). Nothing here is implemented yet: the
> repository contains documentation and agent tooling only. This document condenses
> [SPECIFICATION.md](SPECIFICATION.md) §8, §12, and §24. The backend sections are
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
    O --> T[Trend scoring<br/>velocity · confidence · labels]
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
| **frontend** | Next.js App Router, React, TypeScript, Tailwind, Recharts | Rendering, navigation, and client state. Never collects data and never computes authoritative scores | API only |
| **api** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x | Authentication, workspace authorization, business rules, and read/write through services and repositories. OpenAPI docs | PostgreSQL |
| **worker** | Same Python codebase. APScheduler or a simple loop (decided in Phase 2) | Collection, normalization, classification, discovery, scoring, alerts, and provider health. Independent of the web app being open | PostgreSQL, external providers, AI provider |
| **db** | PostgreSQL: Docker Compose locally, managed in production | The system of record, including job state | n/a |

The api and worker share models and services but run as **separate processes**, so
a slow collection never blocks a web request (specification §8.1).

## 3. Backend modules (planned layout under `backend/app/`)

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

## 5. API conventions (summary)

- REST under `/api/v1`, with OpenAPI generated by FastAPI.
- Paginated lists with server-side filtering and sorting.
- One consistent error envelope.
- Administrative ingestion endpoints are protected.

The exact contracts are agreed in Phase 0D, in [API_CONTRACTS.md](API_CONTRACTS.md).

## 6. Environments and deployment

| Environment | Shape | Status |
|---|---|---|
| Local | PostgreSQL in Docker Compose. api, worker, and frontend run from source. `.env` from `.env.example` | Planned for Phase 1/2 |
| CI | GitHub Actions: Ruff, pytest, type checks, ESLint and tsc, and the coordination tests | Planned |
| Production | Managed PostgreSQL, plus hosting that supports a long-running worker | **Deferred to Phase 7.** Paid and a release decision, so escalated |

## 7. Development tooling (exists today)

The agent coordination tooling in `.agents/skills/agent-coordination/` is development
infrastructure, not part of the product runtime. See
[AGENT_COORDINATION.md](AGENT_COORDINATION.md).

## 8. Open architecture questions

| # | Question | Class |
|---|---|---|
| A1 | APScheduler inside the worker, or a minimal custom loop | Routine (Codex proposes in Phase 2) |
| A2 | Session cookies or bearer tokens for frontend → API authentication | Escalation: security-sensitive. Decide with product question P3 |
| A3 | Shape of the provider adapter's Python interface | Routine (Codex, before the second provider) |
| A4 | Generating frontend TypeScript types from OpenAPI | Routine (Claude, Phase 0D) |
