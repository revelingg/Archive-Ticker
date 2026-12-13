# Archive Ticker

An evidence-based trend-intelligence platform for designer and archive fashion.
Archive Ticker tracks interest in designers, collections, and pieces across
authorized data sources. It aims to show what is rising, how fast, and how
confident that reading is, so emerging demand is visible before it becomes
mainstream.

> **Status: pre-alpha.** There is no application code yet. The project is in
> Phase 0: setting up the development workflow and the specification. See
> [docs/ROADMAP.md](docs/ROADMAP.md).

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

| Document | Contents |
|---|---|
| [docs/SPECIFICATION.md](docs/SPECIFICATION.md) | Complete product and technical specification |
| [docs/AGENT_COORDINATION.md](docs/AGENT_COORDINATION.md) | How the two coding agents hand work to each other |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Milestones and status |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Dated product and architecture decisions |
| `docs/PRODUCT.md`, `ARCHITECTURE.md`, `API_CONTRACTS.md`, `DATABASE.md`, `DATA_POLICY.md`, `FRONTEND_DESIGN_SYSTEM.md` | Focused documents (being written in Phase 0B) |

## How this repository is built

Development uses two AI coding agents under human direction:

- **Claude Code** leads product requirements, frontend, and review.
- **Codex** leads backend and data-engine implementation.

They coordinate asynchronously through task records in
[docs/AGENT_QUEUE/](docs/AGENT_QUEUE/) and [docs/HANDOFFS/](docs/HANDOFFS/), following
a shared skill in [.agents/skills/agent-coordination/](.agents/skills/agent-coordination/).
A human product owner approves scope, merges, and anything involving
credentials or external services.
