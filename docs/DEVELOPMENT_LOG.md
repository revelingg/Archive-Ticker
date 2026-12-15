# Development log

Short and factual: what changed, what was tested, what comes next. Keep each entry to
about five lines. Detail belongs in the task handoffs and in git.

---

## 2026-12-13: Phase 0A, agent coordination (COORD-001, COORD-002)

- **Changed:** added the shared `agent-coordination` skill, the queue helper, the
  automated Codex dispatcher, and delegated autonomy with a decision log (D-001 to D-006).
- **Tested:** 23 coordination tests pass. One manual round trip and several automated
  round trips were verified.

## 2026-12-13: Phase 0B, foundation docs (DOC-001, DB-001)

- **Changed:** added PRODUCT, ARCHITECTURE, DATA_POLICY, DATABASE (Codex),
  `.env.example`, and the expanded AGENTS.md and CLAUDE.md. Each was cross-reviewed by
  the other agent. Merged and pushed to `main`.
- **Tested:** documentation only; the queue validates.

## 2026-12-14: Owner's MVP design adopted; docs lint (DOC-002)

- **Changed:**
  - Added `docs/MVP_HIGH_LEVEL_DESIGN.md`, reconciled through D-007: local MVP, no
    login, Apify reviewed per Actor, four scores, APScheduler, Docker Compose.
  - Added the docs index (`docs/README.md`), `docs/data-sources/`, and
    `scripts/check_docs.py` with a pre-commit hook.
  - Added the code-comment and docs-freshness rules to the agent instructions.
- **Tested:** the lint was checked with temporary sample files, and the pre-commit hook
  blocks failures. 23 coordination tests pass.

## 2026-12-14: Phase 0C, schema v2 and design system (DB-002, FE-001)

- **Changed:**
  - `DATABASE.md` v2 (Codex): four nullable scores with a window; designers unified
    into `entities`; monitoring flags; a merged-target rule.
  - `FRONTEND_DESIGN_SYSTEM.md`: reference analysis (from the theme CSS), tokens,
    sitemap, wireframes, components, display rules, and the 0D data gaps.
- **Tested:** cross-reviewed and accepted, with WCAG contrast computed for every token.
  The docs lint passes.
- **Next:** the owner approves the visual direction (F1, F2). Then Phase 0D, API
  contracts with Codex.

## 2026-12-14: Phase 0D, API contracts (API-001, DB-003)

- **Changed:**
  - `API_CONTRACTS.md` v1 agreed: conventions, the error envelope, keyset pagination,
    score and series selection rules, and every MVP endpoint, with the slice marked.
  - `DATABASE.md` v3 (Codex): discovery evidence links, `origin`, `review_note`,
    `keyword_aliases`, cadence, and quality_status checks.
- **Tested:** 3 Codex validation rounds plus a schema review. The docs lint passes.
- **Next:** Phase 0E, the milestone plan and the first vertical slice proposal, for the
  owner's approval.

## 2026-12-14: Phase 0E, milestone plan and first slice (DOC-003)

- **Changed:** ROADMAP v2 covers milestones M1–M5 (the first vertical slice) and
  M6–M9, the slice proposal (Undercover, with provider A: a manual Trends CSV), and
  owner actions. The BE-001 brief is held for the owner's approval.
- **Tested:** Codex reviewed it twice; 4 planning gaps were fixed. The docs lint passes.
- **Next:** the owner approves the 0E plan, then BE-001 (M1) is dispatched.

## 2026-12-14: M1, backend foundation (BE-001)

- **Changed:** Docker Compose (postgres:16 and api, bound to localhost), the FastAPI app,
  the 14-table Alembic baseline, an idempotent seed (the owner, the default workspace,
  31 designers), 7 catalog endpoints per API v1, and request-scoped workspace context.
- **Tested:** ruff, mypy, `alembic check` clean; 27/27 pytest including Postgres; a live
  API smoke test. One review round, for request-scoped workspace isolation.
- **Next:** M2, the frontend shell and catalog UI (Claude).

## 2026-12-14: M2, frontend shell and catalog UI (FE-002)

- **Changed:** a Next.js 16 frontend with design tokens, the masthead and nav, the
  catalog (search, filters, keyset pagination, Add entity), and the profile (aliases,
  keywords, monitoring). Server components and server actions keep the backend off
  the browser. Types are generated from OpenAPI.
- **Tested:** tsc, eslint, 12 vitest tests, the production build, and 3 Playwright e2e
  tests against the live stack. One Codex review round (typed error narrowing, alias
  conflict links, revalidation).
- **Next:** M3, the first source (provider A, a Trends CSV). It needs the source note
  and the owner's authorization first.

## 2026-12-15: Owner direction D-010; dev error fix; catalog expansion (FE-003, DOC-004, BE-002)

- **Changed:**
  - Fixed the `Date.now()` prerender error on the catalog pages (`io()`), and allowed
    127.0.0.1 hot reload.
  - D-010: Saint Laurent and Dior jeans are the slice; smart aliases; seasonal scoring;
    catalog breadth.
  - The Google Trends CSV source note (pending).
  - The seed catalog moved to `seed_data/catalog.json`: 104 designers and 55 aliases.
- **Tested:** 12 frontend tests; 39 backend tests including Postgres; a live seed run
  twice; live alias search (slp, ysl, and raf simmons resolve correctly).
- **Pending the owner:** the Apify/social data decision, Trends source approval, a
  5-year and related-queries export, and merging M2.
