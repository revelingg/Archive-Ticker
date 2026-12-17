# Archive Ticker

An evidence-based trend-intelligence platform for designer and archive fashion.
Archive Ticker tracks interest in designers, collections, and pieces across
authorized data sources. It aims to show what is rising, how fast, and how
confident that reading is, so emerging demand is visible before it becomes
mainstream.

> **Status: pre-alpha.** M3b adds local social snapshots and Trends ingestion to the catalog API and PostgreSQL
> foundation. See [docs/ROADMAP.md](docs/ROADMAP.md). Last reviewed: 2026-12-17 (BE-014).

## Principles

- **Evidence first.** Every score traces back to dated source observations. AI may
  classify and summarize evidence, but it never invents measurements.
- **Signals stay separate.** Search interest, discussion, views, saves, active
  listings, completed sales, and prices are kept distinct, never blended into one
  "popularity" number.
- **Authorized data only.** Sources use official APIs, licensed feeds, or RSS.
  Public visibility is not treated as permission to scrape.
- **Fixtures are labelled.** Mock or demonstration data is never shown as real.

## Run the catalog locally

Use Docker Compose from the repository root. For a new installation, copy
`.env.example` to `.env` once. Keep an existing `.env` intact. Set
`POSTGRES_USER`, `POSTGRES_DB`, `POSTGRES_PASSWORD` and the matching
`DATABASE_URL` locally. Use localhost in the URL. Compose sets the API's
database host to `db`. PostgreSQL initializes credentials on first volume creation.
Both published ports are loopback-only. The MVP has no login. Keep it private.

```powershell
docker compose build api worker
docker compose up -d --wait db
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.seed
docker compose up -d api
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/entities
```

The repeatable seed reads 104 designers and 55 aliases from
`backend/app/seed_data/catalog.json` (specification ?3.1 and D-010).
Rebuild the API image and rerun the seed after adding entries.
They carry no measurements or scores. The OpenAPI schema is at
`/api/v1/openapi.json`. Use `docker compose stop` to stop services. Keep the
named volume. For migration failures inspect `alembic current` and the error,
correct configuration and retry unapplied work. Repair any applied schema
through a new reviewed forward revision.

### Trends collection (M3a)

After migration and seeding, inspect the two sources and preview a collection.
The preview reads the catalog without writing a run or contacting Apify.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/sources
docker compose run --rm worker python -m app.worker collect --source apify_google_trends --entity dior-jeans --dry-run
```

The seed adds Dior Jeans under Dior with two aliases. Only Saint Laurent and
Dior Jeans start monitored. The first M3a seed switches off the other seeded
designers in older catalogs. Subsequent runs preserve monitoring edits.

The worker exits when scheduling is disabled. Keep `APIFY_LIVE=false` and
`WORKER_SCHEDULE_ENABLED=false` for offline work. Check existing local
configuration separately because updating the example file leaves it untouched.
The default monthly allowance is USD 1.00. Live Trends admission also requires a token,
positive `APIFY_PRICE_PER_ITEM_USD` and positive `APIFY_MARGIN_USD`. Verify both
against provider pricing and set the account limit before any authorized run.
The reservation covers this application's estimates only. CSV stays disabled.

### Social snapshots (M3b, local research only)

After migrating to head and rerunning the seed, preview a single source with
`docker compose run --rm worker python -m app.worker collect --source apify_instagram --entity dior-jeans --dry-run`.
Use `apify_tiktok` with the same entity, or select `saint-laurent`.
Each Actor requires positive result, start and margin allowances in USD.
See the commented examples in `.env.example` and verify prices before live use.
Instagram reserves hashtag posts and details separately.
TikTok reserves at least USD 0.50. The default limits are 20 posts or videos
and 3 hashtag details. Local research only.

With `WORKER_SCHEDULE_ENABLED=true`, the worker reconciles charges, refreshes
Trends for monitored entities (`today 1-m`), then collects social snapshots.
The default `SOCIAL_SCHEDULE=biweekly` runs every 14 days at 04:00 UTC
from Monday 1970-01-05. Use `weekly` for every Monday or `daily` for every day.
At 02:00 UTC the worker clears social titles and excerpts aged 90 days.
With scheduling off, run `python -m app.worker redact` daily from the backend.
Use `python -m app.worker reconcile` to retry reserved Apify charges for
succeeded and failed runs. Before each scheduled cycle, the
worker also checks these charges using run and dataset metadata only. Confirmed
billing replaces the ceiling and frees any excess budget. If billing still lags
24 hours after completion, the worker records `settlement_pending` once.
Missing IDs and failed reads leave completed runs unchanged.

Reconciliation also recovers running jobs older than 30 minutes.
Offline or missing-ID jobs in this group fail with
`stale_run` and keep their reservation. Unverified charges remain reserved.
A recovered provider success does not imply that observations were ingested.

### Backend checks

Use Python 3.12+ and the running local database above. From the project root
in PowerShell, run

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/Activate.ps1
python -m pip install -e "./backend[dev]"
python scripts/check_docs.py
Set-Location backend
ruff check .
ruff format --check .
mypy app tests
pytest
alembic check
```

Most PostgreSQL tests migrate fresh schemas inside rolled-back transactions.
The e2e launcher tests also require a local PostgreSQL role with CREATEDB.
From backend with the virtual environment active, run
`python -m tests.e2e_stack --port 8010` for the writing catalog spec.
Use a loopback DATABASE_URL without query parameters or PostgreSQL service,
hostaddr or options overrides. Each run migrates and seeds a new
`at_e2e_<uuid>` database. Check http://127.0.0.1:8010/api/v1/health before
starting a separate Next server with `API_BASE_URL=http://127.0.0.1:8010`.
Keep read-only specs on the normal stack. For automation, add `--stop-on-eof`, keep
a pipe open to stdin, then close it and await launcher exit before teardown.
Ctrl+C or Windows Ctrl+Break also stops the server and removes its database. A forced kill can leave an orphan that later runs ignore.
For offline API checks use `pytest -m "not postgres"` with the in-memory test
fixture and `alembic upgrade head --sql` for SQL generation. Run the full suite
before acceptance. Run `pytest -m "not postgres" tests/test_plans__fixture.py`
for offline planner refusal and settlement tests.

For the single verified December 17 quota refusal, independently confirm
the call UUID, model and absence of billing before running
`python -m app.worker settle-refusal --id <uuid> --model <verified-model>`
from backend. Stop if the match is uncertain. The update requires that ID
and model, December 17 2026 UTC, exactly $0.4223072 and two NULL token counts. A repeat
or mismatch exits with an error.

### Frontend (Board, Index, Detail, Catalog)

With the API running (above), start the frontend with Node 22 or newer:

```powershell
Set-Location frontend
npm install
npm run dev          # then open http://127.0.0.1:3000 (the Board)
```

The checks are `npm run typecheck`, `npm run lint`, `npm test`, and `npm run build`. The
end-to-end command is `npm run e2e`, which needs the UI started with `npm start` after a
build. Only run the writing catalog spec against the isolated UI described above.
Details are in [frontend/README.md](frontend/README.md).

## Stack

Next.js and TypeScript frontend, FastAPI backend, PostgreSQL with SQLAlchemy and
Alembic. Details are in the [specification](docs/SPECIFICATION.md#8-application-architecture).

## Documentation

Start with the **[docs index](docs/README.md)**, which lists every document and when to
read it. The key ones:

- [docs/PRODUCT.md](docs/PRODUCT.md): what the product does, and the MVP scope.
- [docs/MVP_HIGH_LEVEL_DESIGN.md](docs/MVP_HIGH_LEVEL_DESIGN.md): the MVP system
  design.
- [docs/ROADMAP.md](docs/ROADMAP.md): milestones and status.
- [docs/SPECIFICATION.md](docs/SPECIFICATION.md): the full original specification.

## How this repository is built

Development uses two AI coding agents under human direction:

- **Claude Code** leads product requirements, frontend, and review.
- **Codex** leads backend and data-engine implementation.

They coordinate asynchronously through task records in
[docs/AGENT_QUEUE/](docs/AGENT_QUEUE/) and [docs/HANDOFFS/](docs/HANDOFFS/), following
a shared skill in [.agents/skills/agent-coordination/](.agents/skills/agent-coordination/).
A human product owner approves scope, merges, and anything involving
credentials or external services.
