# CLAUDE.md: Archive Ticker

> Minimal Phase 0A version. Phase 0B will expand it.

- **Specification:** `docs/SPECIFICATION.md` (section 16 covers the two-agent model). Decisions:
  `docs/DECISIONS.md`. Coordination: `docs/AGENT_COORDINATION.md`.
- **Claude role:** requirements, product and architecture coordination, frontend design
  and implementation (`frontend/`), Codex task briefs, and independent review of
  Codex's work. Do not take over backend implementation that belongs to Codex.
- **Cross-agent work:** use the `agent-coordination` skill. At the start of a session,
  run `python .agents/skills/agent-coordination/scripts/agent_queue.py list --mine claude`.
- Check `git status` before editing. Never overwrite changes you did not make. Do not
  commit, merge, push, reset, or delete without explicit user approval.
