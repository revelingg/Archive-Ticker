# BE-001: M1 backend foundation: Compose Postgres, FastAPI skeleton, Alembic baseline, seed, catalog endpoints

Task card: [docs/AGENT_QUEUE/BE-001.md](../AGENT_QUEUE/BE-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** Milestone **M1** ([ROADMAP.md](../ROADMAP.md)). The
  backend runs locally, stores the fashion catalog, and serves it. This is the first
  step of the first vertical slice. **It is gated on the owner approving the 0E plan.**
- **Background and relevant decisions:**
  - D-007: local MVP, no login, one owner, one default workspace, Docker Compose,
    APScheduler later.
  - D-008: no login.
  - DATABASE.md v3 and API_CONTRACTS.md v1 are agreed.
- **Scope (included):**
  1. **Layout:** `backend/` per ARCHITECTURE §3: `app/{api/routes,schemas,services,
     repositories,models,core}`, `alembic/`, `tests/`, `pyproject.toml` (Python
     ≥3.12; FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy 2.x, psycopg 3,
     Alembic; dev: pytest, httpx, ruff, and mypy or pyright).
  2. **`docker-compose.yml`** (repository root): `db` (postgres:16 with a named volume
     and a healthcheck, port 5432 bound to 127.0.0.1) and `api` (port 8000 bound to
     127.0.0.1). Settings come from `.env` (`DATABASE_URL`, and so on).
  3. **Alembic baseline** for the slice tables in DATABASE.md v3: users, workspaces,
     workspace_members, entities, entity_aliases, entity_relationships, keywords,
     keyword_aliases, keyword_entity_links, data_sources, ingestion_runs,
     source_records, observations, and trend_scores. Use the documented constraints,
     checks, and indexes. Name constraints with the pk, fk, uq, ck, and ix prefixes.
  4. **Seed script** (idempotent): one owner user, one default workspace, membership,
     and the specification §3.1 designers as `entities` (`entity_type = designer`,
     `origin = seed`), with the verified aliases (for example `Number (N)ine`, with
     aliases `Number Nine` and `N(N)`).
  5. **Request context:** a dependency that resolves the seeded owner and default
     workspace server-side (no login, D-008). Repositories scope every workspace-owned
     query.
  6. **Endpoints** (API_CONTRACTS v1, exactly): `GET /api/v1/health`,
     `GET /api/v1/entities` (filters, keyset pagination, default sort),
     `POST /api/v1/entities` (aliases and keywords, a 409 with `matches` on
     a duplicate name or alias), `GET /api/v1/entities/{id}` (EntityDetail; with no
     scores yet, `latest_scores` is null), `PATCH /api/v1/entities/{id}`,
     `POST /api/v1/entities/{id}/aliases`, and `POST /api/v1/entities/{id}/keywords`.
     Also the error envelope (§2) and the 404, 409, and 422 mapping.
  7. **Tests:** migration up-from-empty; seed run twice; each endpoint's success and
     failure paths; pagination cursors (including a mismatched cursor returning 400);
     a duplicate or alias 409; **two-workspace isolation** (a second workspace created
     in the test, whose rows are not visible through the default context).
- **Explicit exclusions:**
  - Workers, providers, scoring, the trends, sources, and discovery endpoints, and
    the frontend.
  - Authentication.
  - Any table not listed above (discovery, watchlists, alerts, and so on), which
    later milestones add.
- **Dependencies and prerequisites:**
  - The owner's approval of 0E.
  - **Codex's sandbox has no network access.** In section 2, list the exact commands
    that need it: installing dependencies, pulling Docker images, starting Compose.
    Claude runs them and records the output. Codex writes code and tests that run
    offline once installed.
- **Relevant repository paths and documents:** DATABASE.md, API_CONTRACTS.md,
  ARCHITECTURE.md §2, §3, and §8, `.env.example`, AGENTS.md (conventions, brief
  comments), and specification §3.1 (the seed list).
- **Interfaces / API contracts / schemas / expected inputs and outputs:**
  API_CONTRACTS v1, as listed in scope.
- **Database implications and migrations:** the first Alembic revision. Never edit it
  once applied; later changes are new revisions.
- **Data/provider permissions (if relevant):** none. No provider code.
- **Error, missing-data, and failure behavior:** the API §2 envelope. `/health` returns
  503 when the database is down.
- **Security, privacy, compliance requirements:**
  - Ports are bound to localhost.
  - There are no secrets in code. Settings come only from `.env`, and they validate
    clearly when missing.
  - Do not log `DATABASE_URL` credentials.
- **Acceptance criteria (each one verifiable):**
  1. `alembic upgrade head` on an empty database creates exactly the listed tables,
     with their constraints.
  2. Running the seed twice gives the same row counts.
  3. Every endpoint matches API_CONTRACTS v1 shapes and status codes, and is
     covered by tests.
  4. The workspace isolation test passes.
  5. `ruff check`, `ruff format --check`, the type check, and `pytest` all pass. The
     exact commands and output are in section 4.
  6. `python scripts/check_docs.py` passes. ARCHITECTURE and DATABASE are updated if
     the implementation refines anything, and README gets local run instructions.
- **Required tests and exact expected verification:** as in criteria 1–5. Claude
  re-runs them in review.
- **Commands the owner is expected to run:** none. Claude runs any command that needs
  the network.
- **Branch/worktree expectations:** create the task branch
  `codex/BE-001-backend-foundation` from `main`; Claude creates it before dispatch.
  Codex does not commit; Claude commits.
- **Approval gates and open questions for the user:** this whole task waits for the
  owner's approval of the 0E plan.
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

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
