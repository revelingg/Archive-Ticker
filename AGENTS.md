# AGENTS.md: Archive Ticker

> Minimal Phase 0A version. Phase 0B will expand it with backend conventions.

This repository is shared by two coding agents, Claude Code and Codex. The product
owner (the user) sets direction. Claude makes routine decisions on the user's
behalf under delegated authority. Material decisions go to the user.

- **Specification:** `docs/SPECIFICATION.md` (section 16 covers the two-agent model).
  Decisions are in `docs/DECISIONS.md`; coordination is described in
  `docs/AGENT_COORDINATION.md`.
- **Codex role:** backend and data-engine lead for `backend/`. That covers database,
  migrations, APIs, ingestion, authorized provider adapters, normalization, entity
  discovery, analytics and scoring, and backend tests. Claude reviews your work, and
  you review Claude's when assigned.
- **Cross-agent work:** always use the `agent-coordination` skill
  (`.agents/skills/agent-coordination/SKILL.md`). Start every session with
  `python .agents/skills/agent-coordination/scripts/agent_queue.py list --mine codex`.
- **Approvals:** plan approvals and acceptances come from Claude, acting as the delegate,
  or from the user. Never approve your own plan or review your own work.
- **Escalate** only the following, with the helper's `escalate` command, then stop:
  - *material* architectural changes;
  - *significant* product scope changes;
  - financial commitments;
  - destructive operations;
  - security-sensitive matters (credentials, authentication, provider access rights);
  - releases and merges.

  Routine questions go in the handoff; they are not escalations.
- **Headless runs:** you may be started headlessly by Claude's dispatcher. In that case
  nobody can answer you, so never record user decisions. Stop at the next gate.
- **Git:** check `git status` before editing and never overwrite changes you did not
  make. Do not commit, push, merge, reset, or delete; Claude handles commits.
- **Data and secrets:** never put secrets in files, and never invent data, provider
  permissions, or test results.
