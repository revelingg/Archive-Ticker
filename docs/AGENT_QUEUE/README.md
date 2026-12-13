# Agent task queue

Each file named `<PREFIX>-<NNN>.md` in this folder is a **task card**. Its
frontmatter records the task's current status, owner, and reviewer. Its body is an
append-only activity log. The detailed brief and the conversation for each task
live in `docs/HANDOFFS/<ID>-<slug>.md`.

Delegated and escalated decisions are logged automatically in
[DECISION_LOG.md](DECISION_LOG.md). Manage cards with the helper rather than by hand:

```
python .agents/skills/agent-coordination/scripts/agent_queue.py list --all
```

For the protocol, see `docs/AGENT_COORDINATION.md` and
`.agents/skills/agent-coordination/SKILL.md`.

## Codex quick start

1. Read `AGENTS.md` and the coordination skill. Run `git status` and
   `git branch --show-current`. Stop if someone else's edits overlap your task.
2. Run `python .agents/skills/agent-coordination/scripts/agent_queue.py list --mine codex`.
   Run the same helper with `validate`, then `show <ID>` and read the linked handoff.
3. To claim work, confirm the card is still `assigned` to Codex. Use the helper with
   `move <ID> acknowledged --actor codex --note "..."`. Record the outcome you
   understand, open questions and Git state in handoff section 2.
4. Add files, steps, tests and risks to section 2. If a plan is required, move to
   `plan_proposed` and wait for the requester or user to move it to `in_progress`.
   With `plan_required: false`, Codex can move directly to `in_progress`.
5. Implement only the agreed scope. Run the required checks and inspect the diff.
   If scope must change, move to `blocked` and explain what decision is needed.
6. In section 4, record changes, commands, actual results, skipped tests and limitations.
   Move to `review_requested` and validate the queue. Claude picks up the review. In a
   headless dispatched run, stop there and never record user decisions.
   (Step 6 amended by Claude under COORD-002 for delegated autonomy.)
