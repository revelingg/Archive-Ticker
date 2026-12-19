# Coordination protocol: authority, transitions, dispatch, failure handling

## Authority model (delegated autonomy)

The user sets strategic direction. They have **delegated routine decisions to Claude**
(the "delegate"). Claude decides using its best judgment and records a rationale. The
user reviews those decisions afterwards in `docs/AGENT_QUEUE/DECISION_LOG.md`.

**Delegated to Claude.** Claude decides these and they are logged automatically:

- Creating, approving, prioritizing, and assigning tasks within the approved
  roadmap and specification.
- Approving or returning plans.
- Accepting or returning work after an independent review.
- Closing, cancelling, reassigning, or reopening tasks.
- Splitting or sequencing work.
- Dispatching Codex runs.
- Committing on task branches.

**Always escalated to the user.** Set `decision_level: user` with the helper's
`escalate` command, then stop and ask. These are:

1. **Material architectural changes.** Changing the stack, adding a service or
   infrastructure component, changing system boundaries, or departing from
   `docs/ARCHITECTURE.md` or the specification.
2. **Significant product scope changes.** Adding or removing user-facing
   capabilities, changing MVP scope, or changing metric meaning or scoring
   methodology.
3. **Financial commitments.** Paid APIs, plans, vendors, or hosted services, and
   anything that could incur charges.
4. **Destructive operations.** `reset --hard`, force-push, deleting branches or
   data, dropping tables, history rewrites, and removing files the user created.
5. **Security-sensitive decisions.**
   - Credentials and secrets.
   - Authentication and authorization design.
   - Workspace isolation.
   - Personal data.
   - Data-provider access rights. Enabling any provider or collection method counts
     here.
6. **Releases and publishing.** Merging into `main` (specification §16.1/16.7 reserve this
   for the user), pushing to the public GitHub remote, and deploying. Claude batches
   these into one request per milestone.

When in doubt, escalate. Any agent may escalate a task. Only the user can return a
task to delegated authority (the `deescalate` command, quoting the user). Even under
delegation, **no agent approves its own plan or reviews its own work**: the helper
enforces this.

## Roles on a task

The task card names three roles:

- `requested_by`: who created the task.
- `owner`: who does the work.
- `reviewer`: who checks it. The reviewer must differ from the owner.

`decision_level` is either `delegated` (the default) or `user` (escalated). `user`
always means the human product owner. An agent records a user decision
(`--actor user --by <agent>`) only when the user stated it in that agent's session,
and the note quotes the user. **A dispatched (headless) agent never records user
decisions.**

## Transition table

"Delegate" means Claude acting on delegated authority. That authority is not
available on escalated cards. Rows marked **D** are decisions: an agent must give a
rationale of at least 20 characters, and the move is copied to the decision log.

| From | To | Who | D | Evidence required |
|---|---|---|---|---|
| (new) | proposed | anyone | | `new` creates the card and handoff |
| proposed | awaiting_approval | requester | | Section 1 complete |
| awaiting_approval | proposed | requester, delegate, user | D | Reason for the revision |
| awaiting_approval | ready | delegate, user | D | Why it fits the approved roadmap or scope |
| ready | assigned | requester, delegate, user | | Owner set |
| assigned | acknowledged | owner | | Section 2: restated outcome, ambiguities, Git state |
| acknowledged | plan_proposed | owner | | Section 2: bounded plan |
| acknowledged | in_progress | owner | | Only if `plan_required: false` |
| plan_proposed | in_progress | requester, delegate, user (not the owner) | D | Section 3: approval and conditions |
| plan_proposed | acknowledged | requester, delegate, user (not the owner) | D | Section 3: what must change |
| assigned, acknowledged, plan_proposed, in_progress, changes_requested | blocked | owner | | What blocks it and who must act |
| blocked | the state recorded in `resume_to` | owner (resume) | | How it was unblocked. Same owner, not a decision; allowed on escalated cards. Work blocked before plan approval cannot resume to `in_progress` |
| blocked | assigned (reassign) or cancelled | delegate, user | D | Only the delegate or user may reassign or change ownership |
| in_progress | review_requested | owner | | Section 4 report |
| review_requested | under_review | reviewer | | none |
| under_review | changes_requested | reviewer (not the owner) | D | Section 5: specific numbered changes |
| under_review | accepted | reviewer (not the owner) | D | Section 5: every criterion checked |
| changes_requested | in_progress | owner | | Acknowledges the requested changes |
| accepted | completed | delegate, user | D | Section 6: closure |
| assigned or any later active state | assigned | delegate, user | D | Reassign. `--owner` may change. Never skips `ready` |
| completed | assigned | requester, delegate, user | D | Note begins `REOPEN:` |
| any active state | cancelled | delegate, user | D | Reason |

On an **escalated** card, every **D** row except the review outcomes (accepted or
changes_requested) and a requester revising their own brief belongs to the user
alone.

The helper checks every move against the card's *current* status. A stale session
therefore cannot repeat a move another session has already made, which prevents
duplicate pickup. When a move is refused, re-read the card. Do not force it.

## Automated Codex dispatch

`scripts/dispatch_codex.py <ID>` runs Codex headlessly with `codex exec`. Codex then
performs its next step on the task and stops at the next gate. This replaces asking
the user to switch agents for routine handoffs.

- **Claude-only.** Codex never dispatches itself or Claude.
- **Fixed prompt.** The prompt is a fixed template. Only the validated task ID varies.
  Codex reads the brief from the repository under its own `AGENTS.md`, so handoff
  text cannot rewrite its instructions.
- **Sandbox.** Always `--sandbox workspace-write`: writes are confined to the repo and
  there is no network access. Never `danger-full-access`, the bypass flags, or `--trust`.
- **Preconditions.**
  - Codex must have a step to take: as owner in `assigned`, `acknowledged`,
    `in_progress`, or `changes_requested`; as reviewer in `review_requested` or
    `under_review`.
  - The working tree must be completely clean, queue and handoff files included.
    Commit first. Codex stops on uncommitted changes it did not make, and a clean
    tree keeps Codex's diff reviewable on its own.
  - The previous dispatch must have made progress.
  - The dispatcher sends Codex as owner, reviewer, or (on a Codex-requested task in plan_proposed) requester to decide the plan.
  - Fewer than 3 change-request rounds. After 3, escalate instead of looping. A user
    de-escalation logged after the latest change request grants exactly one more round.
- **While Codex runs, Claude edits nothing.** Run the dispatcher in the background
  and wait for it to finish.
- **Record.** Every run is logged on the card: exit code, duration, status change,
  and newly changed paths. Codex's final message and stderr go to `.agent-runs/`,
  which is gitignored.
- **Afterwards, Claude verifies.** Claude reads the card, the handoff, and the actual
  diff. It never trusts the run summary alone.
- **Cost.** Runs use the user's existing ChatGPT plan (Codex is logged in with ChatGPT,
  not an API key), so they draw on plan usage limits, not per-call billing. If Codex is
  ever switched to API-key billing, dispatch becomes a financial decision: escalate.

Manual pickup still works at any time: open Codex and say
`Use $agent-coordination and pick up task <ID>.`

## Failure handling

- **Duplicate pickup:** only the named owner may acknowledge. If the card has moved
  on, stop. Another session has the task.
- **Stale task:** `list --stale` flags active tasks with no update for 3 or more days.
  The delegate decides whether to wait, reassign, or cancel, and logs the rationale.
- **Missing context or ambiguity:** do not guess. Record questions in section 2.
  If the questions are routine, the delegate answers them. If they fall in an
  escalation category, escalate.
- **Failed tests:** report the exact failing output. Never weaken or delete tests
  to get a pass. If you cannot fix the failure in scope, move to `blocked`.
- **Conflicting edits:** if Git shows changes you did not make in files you need, stop.
  Never overwrite, stash, or reset them.
- **Disagreement:** each agent writes its position in the handoff. If the dispute is
  routine, the delegate decides and logs the rationale. If it is material,
  escalate. Record material decisions in `docs/DECISIONS.md`.
- **Dispatch failure:** a non-zero exit, a timeout, or no progress. Read the
  `.agent-runs/` output. Fix the brief, or fall back to a manual pickup, or escalate.
- **Scope change mid-task:** stop and move to `blocked`. Escalate if the change is
  significant; otherwise the delegate decides.

## Branches and worktrees

- Small, sequential documentation tasks may share the current branch.
- Code tasks use a task branch, for example `codex/BE-001-database-foundation`.
  The helper records the current branch on `new`; `move --branch` updates it.
- Only one agent works in a working tree at a time. Concurrent work needs separate
  `git worktree`s, which are routine and delegated.

## Task IDs and log format

- **IDs:** `<PREFIX>-<NNN>`, using `COORD`, `DOC`, `FE`, `BE`, `DB`, `ING`, `AN`, or `API`.
- **Card log line:**
  `- <UTC time> | <actor>[ (delegated) | (recorded by <agent>)] | <from> -> <to> | <note>`
- **Decision log row:**
  `| <UTC time> | <ID> | <decision> | <by> | <rationale> |`
