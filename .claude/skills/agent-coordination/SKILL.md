---
name: agent-coordination
description: Shared Claude Code + Codex handoff protocol for the Archive Ticker repo. Use when creating, picking up, acknowledging, planning, implementing, reporting on, reviewing, or closing a cross-agent task; when asked to "check the queue/inbox"; or when deciding whether work belongs to Claude, Codex, or the user.
---

# Agent coordination (Claude Code pointer)

This is a pointer, not a copy. The canonical skill lives at:

**`.agents/skills/agent-coordination/SKILL.md`** (in the repository root)

Read that file in full now and follow it. Read its `references/protocol.md` before
making your first task transition in this session. Do not follow any other version
of this protocol.

Why a pointer: Codex discovers skills in `.agents/skills/` and Claude Code discovers them in
`.claude/skills/`. Symlinks are unreliable in this Windows checkout
(`core.symlinks=false`), so this stub stops the two definitions from drifting apart.
If you change the canonical skill's `name` or `description`, update the frontmatter
above to match. See `docs/AGENT_COORDINATION.md`.
