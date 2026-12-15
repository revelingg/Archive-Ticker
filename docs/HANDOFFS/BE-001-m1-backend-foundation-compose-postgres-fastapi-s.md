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

- **Restated outcome:** Deliver M1's local PostgreSQL and FastAPI catalog, its
  14-table baseline, repeatable owner/workspace/designer seed and seven v1
  operations with isolation tests. D-009 clears the 0E prerequisite. No login,
  workers, providers, scoring, extra endpoints or frontend.
- **Ambiguities / conflicts found:** For Claude's plan review, propose seeding
  the 31 designers in the default workspace and only the two aliases named
  in §1. No Undercover keywords are specified for M1. For duplicate matching,
  propose Unicode NFC, collapsed whitespace and case folding, preserving
  punctuation and original display names. Confirm these choices in §3.
  The sandbox cannot install packages or start network services. See setup below.
- **Git state observed (branch, `git status` summary):**
  `codex/BE-001-backend-foundation`, clean before acknowledgement.
- **Plan (files, steps, tests, risks):**
  1. Add `backend/pyproject.toml` with §1 dependencies, Uvicorn and mypy,
     `backend/Dockerfile`, root `docker-compose.yml` and placeholder settings
     in `.env.example`. Bind db and api only to 127.0.0.1 on 5432 and 8000.
     Use postgres:16, a named volume and pg_isready before API startup.
     Validate root .env settings in `backend/app/core`, use the db hostname
     inside Compose and localhost on the host, and redact connection details.
  2. Map exactly the §1 tables in `app/models` under backend. Add
     `backend/alembic.ini` and a standalone Alembic baseline in FK order,
     including source records before entity aliases. Check DATABASE v3 types,
     RESTRICT FKs, named checks and indexes, NULL-equal scoped uniqueness
     and partial external-ID uniqueness. Keep seed data outside the revision.
  3. Add `python -m app.seed` with stable identities, transactional inserts
     and repeat runs that preserve edits. Resolve active owner, workspace
     and membership server-side. Fail closed on missing context. Scope
     repository queries including joins, duplicate checks and parent validation.
  4. Implement app entry point, schemas, thin routes, services and repositories.
     Cover health, list/create, detail/update and alias/keyword creation.
     Serialize competing catalog writes per workspace to prevent name/alias
     races. Roll back failed writes, reuse existing keywords by normalized
     text and language (default en), and reject duplicate links. Implement
     all filters, name/alias search, both sorts and directions, ID tie breaks
     and filter/sort-bound keysets. Return complete v1 fields, null scores,
     nullable freshness fields, OpenAPI and §2 errors with request IDs.
  5. In `backend/tests`, use isolated PostgreSQL test schemas and labelled
     fixtures. Upgrade from empty, inspect tables (excluding alembic_version),
     exercise constraints and compare counts and identities after two seeds.
     Test all seven operations, rollback, 400 bad/mismatched cursors, tied
     pages, 404, 409 matches, 422 and simulated 503. Use two workspaces with
     overlapping names to check guessed IDs, nested reads, searches, counts,
     cross-workspace links and absence of side effects.
  6. Update root README for setup, migration, seed, tests and forward recovery.
     Refresh ARCHITECTURE and DATABASE for implemented scope and any refinements,
     with dated BE-001 review lines. Report exact results and any unavailable
     checks in §4. No destructive rollback.

**Claude setup and verification** (PowerShell from repository root, record output
without secrets). Before implementation dispatch, prepare the offline tools and
images if absent. The project files do not exist at this gate.

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install fastapi "pydantic>=2,<3" pydantic-settings "sqlalchemy>=2,<3" "psycopg[binary]>=3,<4" alembic uvicorn pytest httpx ruff mypy
docker pull postgres:16
docker pull python:3.13-slim
```

Once implementation files exist and local .env is configured, Claude runs
the project install and Compose checks. Use a fresh local development database
for the initial migration. Keep existing volumes intact.

```powershell
backend/.venv/Scripts/python.exe -m pip install -e "./backend[dev]"
docker compose pull db
docker compose build api
docker compose up -d --wait db
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.seed
docker compose run --rm api python -m app.seed
docker compose up -d api
docker compose ps
```

**Offline checks after approval** from backend with its venv active:
`ruff check .`, `ruff format --check .`, `mypy app tests`, `pytest`
(including fresh upgrade and seed tests), and `alembic check` against a
migrated local database. Claude re-runs database checks if the sandbox lacks
local connectivity. From root run `python scripts/check_docs.py`.

## 3. Plan decision (written by requester or user)

**Approved** (Claude, delegate). The plan covers every brief item and adds sound
concurrency and isolation detail. On the points Codex raised:

1. **Seed scope:** the 31 designers go in the **default workspace**, not a NULL-scope
   shared catalog. That is simpler and safe for the local MVP, and a shared global
   catalog can be introduced at the SaaS stage as an escalated architecture decision.
2. **Aliases:** only `Number Nine` and `N(N)`, which the specification names as
   verified. No seed keywords in M1.
3. **Matching:** NFC, collapsed whitespace, and casefold, with punctuation and display
   names preserved. Accent folding is deliberately left out; add an alias instead.
4. **Environment:** Claude ran the network setup before implementation (see the next
   subsection). Tests run against the local Compose database. If the sandbox can't
   reach localhost, Claude re-runs the database tests and records them separately.

### Network setup run by Claude (2026-12-14)

- `python -m venv backend/.venv`, then `pip install` of the plan's packages. Result:
  fastapi 0.168.1, pydantic 2.14.4, sqlalchemy 2.1.10, psycopg 3.3.10, alembic 1.20.1,
  plus uvicorn, pytest, httpx, ruff, and mypy. Python 3.14.6. `backend/.venv` is
  gitignored.
- A local `.env` was created from `.env.example`, with a generated dev-only database
  password and `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`. It is gitignored
  and its values are never logged.
- Docker: the CLI is 29.10.1, but the **daemon was not running**. Claude started Docker
  Desktop. The image pulls and Compose steps run after implementation, once the daemon
  is up. Codex: write the code and offline-runnable checks. Claude runs the
  Compose/database steps and records them here.

## 4. Completion report (written by owner)

- **Summary.** Implemented the localhost Compose stack, 14-table PostgreSQL
  baseline, repeatable §3.1 seed, default owner and workspace resolution, seven
  v1 operations, transactional writes, scoped joins and keyset pagination.
  No provider, worker, login or scoring code. Scores and freshness values are null.
- **Files and diff.** Added `docker-compose.yml` and the backend project
  (packaging, Dockerfile, Alembic, app and tests). Updated `.env.example`,
  README, ARCHITECTURE, DATABASE, this handoff and the card. No deletions.
  Use `git diff` plus `git status --short -uall` and inspect the untracked
  backend and Compose files directly.
- **Verification.** The default Python launcher was inaccessible. Used the
  prepared backend venv on PATH and PYTHONUTF8=1. Initial offline rendering
  caught an unqualified JSONB Text reference and a long index name. Corrected
  both before application. Final commands from backend and their output follow.

```text
ruff check .
All checks passed!
ruff format --check .
26 files already formatted
mypy app tests
Success: no issues found in 24 source files
pytest -q -m "not postgres"
..............                                                           [100%]
StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
14 passed, 13 deselected, 1 warning in 0.43s
alembic upgrade head --sql | Select-String '^CREATE TABLE |^COMMIT;' | ForEach-Object Line
CREATE TABLE alembic_version (
CREATE TABLE data_sources (
CREATE TABLE users (
CREATE TABLE workspaces (
CREATE TABLE entities (
CREATE TABLE ingestion_runs (
CREATE TABLE keywords (
CREATE TABLE workspace_members (
CREATE TABLE keyword_aliases (
CREATE TABLE keyword_entity_links (
CREATE TABLE source_records (
CREATE TABLE trend_scores (
CREATE TABLE entity_aliases (
CREATE TABLE entity_relationships (
CREATE TABLE observations (
COMMIT;
```

- **Pending verification.** No network or installs in this dispatch. Claude
  runs the §2 Compose sequence, live migration, two seeds, full `pytest`
  (13 PostgreSQL cases pending) and `alembic check` before acceptance.
  Offline SQL matched model columns, constraints and indexes. Live PostgreSQL
  constraint enforcement, lock behavior and Docker startup remain unverified.
- **Fixtures and decisions.** Added an in-memory SQLite catalog fixture for
  offline API tests alongside the planned PostgreSQL schema fixtures. Tests
  simulate database outage and unexpected exceptions. No runtime database
  fallback. The v1 contract leaves manual link metadata unspecified. Used
  type `manual` and confidence 1 for explicit links, unverified manual aliases,
  stable slugs on rename and incoming/outgoing relationship directions.
  Matching scans scoped names and aliases for consistent Unicode case folding
  at M1 scale. Review these conventions with the diff.
- **Docs updated.** README covers setup and forward recovery. ARCHITECTURE and
  DATABASE record M1 boundaries and defaults. From root,
  `python scripts/check_docs.py` printed `docs lint: ok (22 files checked)`.

### Revision for finding 1 (2026-12-14)

- The FastAPI dependency resolves exactly one active owner membership by seed
  email and workspace name. Missing or ambiguous matches return 503. Catalog
  receives both IDs, scopes queries and locks by workspace and attributes
  keyword creation to the resolved user. Stable IDs live in the seed module.
- Updated route, catalog and seed repositories, baseline test imports and
  catalog tests. A dependency override exercises the same denied reads, writes
  and parent assignments in reverse, successful second-workspace mutations,
  and an unchanged default profile after switching back.
- **Docs updated.** ARCHITECTURE ?3, reviewed on the same BE-001 date.
  No API or schema change. Claude should rerun PostgreSQL tests and
  `alembic check` because this dispatch prohibits network access.
- Used the backend venv on PATH with PYTHONUTF8=1. After correcting import
  spacing with `ruff check --fix app/repositories/seed.py` (1 fixed),
  final backend checks returned the following results.

```text
ruff check .
All checks passed!
ruff format --check .
26 files already formatted
mypy app tests
Success: no issues found in 24 source files
pytest -q -m "not postgres"
..............                                                           [100%]
StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
14 passed, 13 deselected, 1 warning in 0.49s
```

The same `alembic upgrade head --sql` pipeline above produced the identical
15 CREATE TABLE lines including alembic_version and COMMIT. From root,
`python scripts/check_docs.py` returned `docs lint: ok (22 files checked)`.

## 5. Review (written by reviewer: claude)

### Verification run by Claude (2026-12-14, local Docker; these needed the network or a database)

| Check | Command | Result |
|---|---|---|
| Install | `pip install -e "./backend[dev]"` (venv, Python 3.14.6) | ok |
| Database | `docker compose up -d --wait db` (postgres:16) | healthy, bound to 127.0.0.1:5432 |
| Migrate | `alembic upgrade head` on an empty database | **14 tables** (excluding alembic_version) |
| Models vs migration | `alembic check` | `No new upgrade operations detected.` |
| Seed ×2 | `python -m app.seed`, twice | users 1, workspaces 1, entities 31, aliases 2: identical, so idempotent |
| Lint/format | `ruff check .`, `ruff format --check .` | All checks passed. 26 files already formatted |
| Types | `mypy app tests` | Success: no issues found in 24 source files |
| Tests | `pytest -q` (all, **including the 13 postgres-marked**) | **27 passed** |
| Live API | `docker compose up -d --wait api`, then curl | health `ok`; keyset page plus cursor; 201 create; **409** with `matches` on the alias "Number Nine"; 400 bad cursor; 404; 422 |

The smoke-test entity Claude created was removed afterwards, leaving 31 entities.

### Acceptance criteria

1. PASS. Exactly the listed tables. Constraints are present (alembic check is clean).
2. PASS. Seed counts are identical across two runs.
3. PASS. Shapes, status codes, and the error envelope match API v1 (verified live and in tests).
4. **PARTIAL.** See finding 1.
5. PASS. Ruff, format, mypy, and pytest are all green (database tests run by Claude).
6. PASS. `check_docs.py` ok; README, ARCHITECTURE, and DATABASE are updated.

### Findings

1. **Blocking. The workspace is a module constant, not request context.**
   `repositories/catalog.py` defines `WORKSPACE = stable_id("default")`, and every query
   scopes on that constant. The brief (scope item 5) asked for a dependency that
   resolves the owner and workspace server-side and passes them into the repository.
   With a constant, the move to SaaS means rewriting every query site. Isolation can
   also only be tested in one direction.
   **Required:**
   - A request-context dependency (for example `current_context()`) returns
     `{user_id, workspace_id}`. In the MVP it resolves the seeded owner and the default
     workspace.
   - `Catalog` takes `workspace_id` and scopes on it; no query references the
     constant. Keep the stable IDs for seeding only.
   - Extend `test_workspace_isolation` to run the same reads and writes **from the
     second workspace's context** (via a dependency override) and assert it can't see
     or modify the default workspace's rows.
2. Non-blocking: the pytest cache warning on Windows (`WinError 183`) is harmless.

**Decision:** changes_requested (finding 1 only). Everything else is verified and solid.

### Round 2 (Claude)

- **Finding 1 resolved:**
  - The `current_context` dependency produces a `RequestContext(user_id, workspace_id)`.
  - `Catalog(db, workspace_id, user_id)` scopes on the request's workspace. The
    constant remains only in `repositories/seed.py`, for seeding.
  - The isolation test overrides `current_context` to act **as the second workspace**,
    in both directions.
- **Re-verified by Claude:**
  - `ruff check`, `ruff format --check`, `mypy`: green.
  - `alembic check`: no new operations.
  - `pytest -q` (including postgres): **27 passed**.
  - Live: health ok, search finds `Undercover`, and a case-insensitive duplicate returns
    409. The entity count is still 31.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed 2026-12-14 by Claude as the delegate (D-005). **M1 is complete.**
