# Coordination protocol: transitions and failure handling

## Roles on a task

The task card names three roles:

- `requested_by`: the agent or user who created the task.
- `owner`: who does the work.
- `reviewer`: who checks it.

`user` always means the human product owner. An agent may record a user decision
(`--actor user --by <agent>`) only when the user stated it in the current session.
The note must quote or closely paraphrase the user's words.

## Transition table

| From | To | Who | Evidence required (in handoff file and/or log note) |
|---|---|---|---|
| (new) | proposed | anyone | `new` creates the card and handoff |
| proposed | awaiting_approval | requester | Section 1 complete; no empty required fields |
| awaiting_approval | proposed | requester, user | Reason for the revision |
| awaiting_approval | ready | user | The user's approval, quoted |
| ready | assigned | requester, user | The owner is set on the card |
| assigned | acknowledged | owner | Section 2: restated outcome, ambiguities, Git state |
| acknowledged | plan_proposed | owner | Section 2: bounded plan (files, steps, tests, risks) |
| acknowledged | in_progress | owner | Allowed only if `plan_required: false` |
| plan_proposed | in_progress | requester, user | Section 3: "Approved", with any conditions. Scope changes need the user |
| plan_proposed | acknowledged | requester, user | Section 3: what must change in the plan |
| assigned, acknowledged, plan_proposed, in_progress, changes_requested | blocked | owner | Log note: what blocks it and who must act |
| blocked | acknowledged, in_progress | owner | Log note: how it was unblocked |
| in_progress | review_requested | owner | Section 4 completion report filled in |
| review_requested | under_review | reviewer | none |
| under_review | changes_requested | reviewer | Section 5: specific, numbered required changes |
| under_review | accepted | reviewer | Section 5: every acceptance criterion checked individually |
| changes_requested | in_progress | owner | Log note acknowledging the requested changes |
| accepted | completed | user | Section 6: the user's closure or merge decision |
| any active state | assigned | user | Reassign or reopen. `--owner` may change. Log says why |
| completed | assigned | user, requester | Reopen. Log note starts with `REOPEN:` and gives the reason |
| any non-terminal | cancelled | user | Reason |

The helper script enforces this table. Each move is checked against the card's
current status, so a stale session cannot apply a move that another session has
already made. This is what prevents duplicate pickup. When a move is refused,
re-read the card. Do not force it.

## Failure handling

- **Duplicate pickup:** only the named owner may acknowledge. If the card is already
  `acknowledged` or further along, another session has it. Do not work on it, and
  tell the user.
- **Stale task:** `list --stale` flags active tasks with no update for 3 or more days.
  The requester asks the user whether to wait, reassign (`→ assigned`), or cancel.
  Never take over another agent's task without the user's decision.
- **Missing context or ambiguity:** do not guess. Record the questions in section 2,
  move to `blocked` (or `plan_proposed` with explicit open questions), and tell the user.
- **Failed tests:** report the exact failing output in section 4. Do not weaken or
  delete tests to get a pass. If you cannot fix the failure in scope, stay in
  `in_progress` or move to `blocked`, and explain why.
- **Conflicting edits:** if `git status` or `git diff` shows changes you did not make
  in files you need, stop and ask. Do not overwrite, stash, or reset. When both agents
  need the same file, agree first in the handoff. One agent edits; the other reviews.
- **Disagreement:** each agent writes its position with reasoning in the handoff.
  The user decides. Record material decisions in `docs/DECISIONS.md`.
- **Tool unavailable:** say what you could not run and give the exact command for the
  user to run. Never mark a check as passed when you did not run it.
- **Scope change mid-task:** stop, move to `blocked`, and ask the user. Do not quietly
  expand or shrink the scope.

## Branches and worktrees

- Small, documentation-only tasks done one after another may use the current branch.
  Commit only when the user asks.
- Code tasks use a task branch such as `codex/BE-001-database-foundation` or
  `claude/FE-001-editorial-shell`. Record the branch name in the card's `branch:` field.
- If both agents must work at the same time, use separate `git worktree`s. Create
  them only with the user's approval. Never share one working tree for concurrent edits.

## Task IDs

`<PREFIX>-<NNN>`. Suggested prefixes: `COORD` (coordination), `DOC`, `FE`, `BE`,
`DB`, `ING` (ingestion), `AN` (analytics), `API`. The script assigns the next
free number for a prefix.

## Log line format

`- <UTC ISO timestamp> | <actor>[ (recorded by <agent>)] | <from> -> <to> | <note>`

Free-form notes that do not change status use `<status> -> <status>` (the same state on
both sides) via `agent_queue.py note`.
