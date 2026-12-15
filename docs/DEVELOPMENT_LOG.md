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
- **Next:** DB-002 (Codex: schema changes from D-007). FE-001 (Phase 0C design system).
