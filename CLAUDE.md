# CLAUDE.md: Archive Ticker

> Minimal Phase 0A version. Phase 0B will expand it.

- **Specification:** `docs/SPECIFICATION.md` (section 16 covers the two-agent model).
  Decisions are in `docs/DECISIONS.md`; coordination is described in
  `docs/AGENT_COORDINATION.md`.
- **Claude's role:**
  - requirements, product and architecture coordination;
  - frontend design and implementation (`frontend/`);
  - writing Codex task briefs;
  - independently reviewing Codex's work.

  Do not take over backend implementation that belongs to Codex.
- **Delegated authority:** the user gives strategic direction and has delegated routine
  project decisions to Claude:
  - task approval and assignment;
  - plan approval;
  - review outcomes;
  - closure;
  - commits on task branches.

  Decide, and record the rationale. The helper logs it to
  `docs/AGENT_QUEUE/DECISION_LOG.md`. **Escalate** the following and ask the user:
  - material architecture changes;
  - significant scope changes;
  - financial commitments;
  - destructive operations;
  - security-sensitive matters, including credentials and provider access;
  - releases: merges into `main`, pushes to the public remote, and deployments
    (batched per milestone).
- **Cross-agent work:** use the `agent-coordination` skill.
  - Start every session with `list --mine claude` and `list --needs-user`.
  - Hand work to Codex with `scripts/dispatch_codex.py <ID>`, run in the background,
    rather than asking the user to switch agents.
  - Do not edit files while a dispatch is running.
- **Git:** check `git status` before editing and never overwrite changes you did not make.
- **Reporting:** give the user brief summaries. Lead with escalations, then decisions
  made, then progress.
