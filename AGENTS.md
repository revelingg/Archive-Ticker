# AGENTS.md: Archive Ticker

> Minimal Phase 0A version. Phase 0B will expand it with backend conventions.

You are working in a repository shared by two coding agents: Claude Code and Codex.
The product owner (the user) makes the final decisions.

- **Specification:** `docs/SPECIFICATION.md` (section 16 covers the two-agent model). Decisions:
  `docs/DECISIONS.md`. Coordination: `docs/AGENT_COORDINATION.md`.
- **Codex role:** backend and data-engine lead (`backend/`): database, migrations, APIs,
  ingestion, authorized provider adapters, normalization, entity discovery,
  analytics and scoring, backend tests. Claude reviews your work.
- **Cross-agent work:** always use the `agent-coordination` skill
  (`.agents/skills/agent-coordination/SKILL.md`). At the start of a session, run
  `python .agents/skills/agent-coordination/scripts/agent_queue.py list --mine codex`
  and handle only the tasks where you hold the role the next step needs.
- Check `git status` before editing. Never overwrite changes you did not make. Do not
  commit, merge, push, reset, or delete without explicit user approval.
- Never put secrets in files. Never invent data, provider permissions, or test results.
