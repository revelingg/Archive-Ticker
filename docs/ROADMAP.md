# Roadmap

> **Status:** Active · Last reviewed: 2026-12-14 (API-001). Only verified work is marked
> done. Phase definitions are in [SPECIFICATION.md](SPECIFICATION.md) §17. The full
> milestone plan is written in Phase 0E.

**Goal:** a local, single-owner MVP first ([MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md),
D-007), designed so it can grow into a SaaS product.

## Phases

| Phase | Objective | Status |
|---|---|---|
| 0A | Claude ↔ Codex coordination skill and queue | **Done** (2026-12-13) |
| 0B | Repository audit, agent instructions, focused docs | **Done** (2026-12-13) |
| 0C | Design direction: reference analysis, design system, sitemap, wireframes | **Done** (2026-12-14). The owner approved the visual direction and the no-login local MVP (D-008) |
| 0D | API contracts agreed with Codex | **Done** (2026-12-14). API-001 was agreed, and DATABASE.md v3 was added by DB-003 |
| 0E | Milestone plan and the first implementation handoff | Next. Ends with the owner approving the first vertical slice |
| 1 | Database, migrations, seed catalog | Not started |
| 2 | First authorized data provider | Not started. **Blocked on owner actions** |
| 3+ | Discovery, scoring, dashboard, watchlists (specification §17) | Not started |

**First vertical slice (D-007), proposed to the owner before building:** one entity, one
authorized provider, persisted observations, a score, and a dashboard view.

## Owner actions

These are things only the owner can do: accounts, applications, keys, spending. Claude
flags each one when it becomes needed. Items marked **start early** have approval
delays, so it is worth starting them before Phase 2. Never paste keys into chat or
files: put them in your local `.env` using the variable names shown.

| # | Action | Needed by | Cost | Env var(s) |
|---|---|---|---|---|
| O1 | **Start early:** apply for Google Trends API alpha access (developers.google.com/search/apis/trends) | Phase 2, if Trends is the first search source | Free | `GOOGLE_TRENDS_API_CREDENTIALS` |
| O2 | **Start early:** create a Reddit developer app and check its Data API terms for your use | Phase 2, if Reddit is chosen | Free for limited non-commercial use. Commercial use needs Reddit's agreement | `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` |
| O3 | Choose the first sources (P1, P2 in [PRODUCT.md](PRODUCT.md)) and name the fashion publications whose RSS feeds you want | Start of Phase 2 | n/a | n/a |
| O4 | Create a Google Cloud project with a YouTube Data API key (optional source) | Phase 2+, if chosen | Free quota | (named when it is added) |
| O5 | AI provider key, *if* the AI provider is approved (P4: Anthropic is recommended) and you approve the spend. Set a monthly limit | Phase 3 (AI discovery) | Paid | `ANTHROPIC_API_KEY` |
| O6 | Apify account, only if an Actor is approved | When an Actor is approved | Paid | `APIFY_API_TOKEN` |

Nothing is needed yet. Phases 0C–1 run without any keys.
