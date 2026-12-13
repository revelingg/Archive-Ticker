# Agent task queue

Each file named `<PREFIX>-<NNN>.md` in this folder is a **task card**. Its
frontmatter records the task's current status, owner, and reviewer. Its body is an
append-only activity log. The detailed brief and the conversation for each task
live in `docs/HANDOFFS/<ID>-<slug>.md`.

Manage cards with the helper rather than by hand:

```
python .agents/skills/agent-coordination/scripts/agent_queue.py list --all
```

For the protocol, see `docs/AGENT_COORDINATION.md` and
`.agents/skills/agent-coordination/SKILL.md`.
