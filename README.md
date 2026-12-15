# Archive Ticker

An evidence-based trend-intelligence platform for designer and archive fashion.
Archive Ticker tracks interest in designers, collections, and pieces across
authorized data sources. It aims to show what is rising, how fast, and how
confident that reading is, so emerging demand is visible before it becomes
mainstream.

> **Status: pre-alpha.** There is no application code yet. The project is in Phase 0
> (foundations and design). It is being built first as a **local MVP**; the end goal
> is a SaaS product. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Principles

- **Evidence first.** Every score traces back to dated source observations. AI may
  classify and summarize evidence, but it never invents measurements.
- **Signals stay separate.** Search interest, discussion, views, saves, active
  listings, completed sales, and prices are kept distinct, never blended into one
  "popularity" number.
- **Authorized data only.** Sources use official APIs, licensed feeds, or RSS.
  Public visibility is not treated as permission to scrape.
- **Fixtures are labelled.** Mock or demonstration data is never shown as real.

## Planned stack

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
