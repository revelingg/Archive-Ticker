# COORD-002: Delegated autonomy and automated Codex dispatch

Task card: [docs/AGENT_QUEUE/COORD-002.md](../AGENT_QUEUE/COORD-002.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** The user wants to give strategic direction
  without approving every intermediate step. Their instruction (2026-12-13): *"update our
  agent coordination protocol to establish delegated autonomy... Only escalate material
  architectural changes, significant product scope changes, financial commitments,
  destructive operations, security-sensitive decisions, and releases... Evaluate
  automated Codex invocation to minimize manual handoffs."*
- **Background and relevant decisions:** COORD-001 (manual round trip) passed. New
  decisions D-005 (delegated autonomy) and D-006 (automated dispatch) are in
  `docs/DECISIONS.md`.
- **Scope (included):**
  - `.agents/skills/agent-coordination/SKILL.md`
  - `references/protocol.md`
  - `scripts/agent_queue.py`: delegate role, `decision_level`, `escalate`,
    `deescalate`, decision log, no-self-approval rule, `list --needs-user`, automatic
    branch field.
  - New `scripts/dispatch_codex.py`.
  - `AGENTS.md`, `CLAUDE.md`, `docs/AGENT_COORDINATION.md`, `docs/DECISIONS.md`,
    `docs/ROADMAP.md`, `docs/DEVELOPMENT_LOG.md`, `.gitignore` (`.agent-runs/`), and
    step 6 of the Codex quick start in `docs/AGENT_QUEUE/README.md`.
- **Explicit exclusions:** No application code. No changes to `docs/SPECIFICATION.md`.
  No push to the remote.
- **Dependencies and prerequisites:** COORD-001 completed.
- **Relevant repository paths and documents:** As listed in scope. The review diff is
  the COORD-002 implementation commit; see section 4.
- **Interfaces / API contracts / schemas / expected inputs and outputs:**
  - Helper CLI: the existing subcommands are unchanged and backwards-compatible.
    New: `escalate`, `deescalate`, `note --decision`, `list --needs-user`,
    `move --branch`, and `new --escalate`.
  - Card frontmatter gains an optional `decision_level`; a missing value means
    `delegated`.
- **Database implications and migrations:** None.
- **Data/provider permissions (if relevant):** Not applicable.
- **Error, missing-data, and failure behavior:** Covered in the `protocol.md` failure
  handling and the dispatcher's guards.
- **Security, privacy, compliance requirements:**
  - The dispatcher must never use `danger-full-access`, the bypass flags, or `--trust`.
  - Handoff text must never be interpolated into the Codex command line.
  - No secrets anywhere.
- **Acceptance criteria (each one verifiable):**
  1. The escalation categories in `protocol.md`, `SKILL.md`, `AGENTS.md`, `CLAUDE.md`, and
     `AGENT_COORDINATION.md` match the user's list and are mutually consistent.
  2. `agent_queue.py`: an agent cannot approve its own plan or review its own work; on an
     escalated card the delegate cannot approve or close; delegated decisions require a
     rationale of at least 20 characters and are appended to `DECISION_LOG.md`.
  3. The `TRANSITIONS` table in `agent_queue.py` matches the table in `protocol.md`.
  4. `dispatch_codex.py` uses only `--sandbox workspace-write`; the prompt contains only
     the fixed template plus the task ID; it refuses on: no Codex step, a dirty tree,
     no progress, and 3 or more change-request rounds.
  5. `agent_queue.py validate` passes on the real queue, and COORD-001 (with no
     `decision_level` field) still validates.
  6. There are no contradictions with `docs/SPECIFICATION.md` §16 that would silently
     override it. Flag any you find; the spec still says "user approves merges".
- **Required tests and exact expected verification:** The reviewer re-runs the helper
  in a throwaway copy, or reasons about the code paths, for criteria 2–4, and runs
  `validate` on the real queue.
- **Commands the owner is expected to run:** n/a (Claude is the owner).
- **Branch/worktree expectations:** `claude/COORD-000-agent-coordination`. The reviewer
  does not commit.
- **Approval gates and open questions for the user:** The user directly instructed this
  task. Open question: should the specification §16.1/16.7 text ("user approves merges")
  be amended to reference D-005? I propose yes, as part of Phase 0B.
## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:** Implement delegated autonomy and automated Codex dispatch, as
  specified directly by the user.
- **Ambiguities / conflicts found:** The specification §16 still describes the user
  approving merges. See the open question in section 1.
- **Git state observed (branch, `git status` summary):** On
  `claude/COORD-000-agent-coordination`, after committing the COORD-001 records.
- **Plan (files, steps, tests, risks):** `plan_required: false`: the user specified the
  work directly. The scope is listed in section 1.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:**
  - Added the delegated-authority model, enforced by the helper.
  - Added the escalation command and the decision log.
  - Added the Claude-only headless dispatcher for Codex.
  - Updated the skill, the protocol, the agent instructions, and the documentation.
- **Files created / modified / deleted:**
  - Created: `scripts/dispatch_codex.py`.
  - Modified: `SKILL.md`, `references/protocol.md`, `scripts/agent_queue.py`, `AGENTS.md`,
    `CLAUDE.md`, `.gitignore`, `docs/AGENT_COORDINATION.md`, `docs/DECISIONS.md`,
    `docs/ROADMAP.md`, `docs/DEVELOPMENT_LOG.md`, and `docs/AGENT_QUEUE/README.md`.
    The README change keeps Codex's COORD-001 section and amends step 6.
- **Diff (or how to view it):** `git diff 5dd31d0..HEAD`. It covers two commits:
  `ef6b61c` (the main change) and a follow-up that fixes the dispatcher's printed
  command.
- **Commands actually run and their results:**
  - Throwaway repo (scratchpad): the helper was taken through a full lifecycle with
    delegated approvals, escalation, and de-escalation. These were all refused as
    expected:
    - owner the same as reviewer at creation;
    - a decision with a short rationale;
    - Codex approving its own plan;
    - delegated closure on an escalated card;
    - dispatch with a dirty tree;
    - dispatch with no Codex step.
  - The decision log was written as expected. `validate` reported `ok: 1 task card(s)
    valid`.
  - Headless read-only smoke test: `codex exec --sandbox read-only` found the skill and
    ran `list --all` and `validate`, with no files changed (exit 0, 22 s).
- **Tests not run and why:** No automated test suite exists yet. The project has no
  test harness, which is a Phase 0B item.
- **Mocked / incomplete / unverified behavior:** The write-mode dispatch is verified by
  this review run itself.
- **Deviations from the approved plan:** None.
- **Follow-up work:** Amend specification §16 to reference D-005 (Phase 0B). Consider
  unit tests for `agent_queue.py` once the project has a test harness.

### Revision 1 (Claude, after Codex review round 1)

The base for the review diff is the commit "COORD-002: Codex review (changes_requested)...".
View it with `git log --oneline -8`, then `git diff <that commit>..HEAD`.

Each blocking finding was first reproduced independently in a throwaway repo, then fixed.

| Finding | Fix |
|---|---|
| 1. Escalation wording too broad | `AGENTS.md` and the dispatch prompt now say *material* architecture and *significant* scope, and add "routine questions are not escalations". |
| 2. Plan bypass through `blocked` | A `resume_to` field is set on entering `blocked`. The owner may resume only there. Work blocked before plan approval cannot resume to `in_progress`. |
| 2b. Short decision note written before failing | Validation now happens before any write, in both `note --decision` and `escalate`. |
| 3. Reassignment skipped `ready` | Reassignment is limited to `assigned` and later states (`REASSIGNABLE`), in both the script and `protocol.md`. |
| 4. Round counting and the no-progress guard | Log lines are parsed; only real `under_review -> changes_requested` transitions count. The latest DISPATCH entry is found even when notes follow it, and `--force` is the explicit retry. `--allow-dirty` was removed. A `git status` failure now aborts. |
| 6. Merge authority | Accepted the conservative reading. Merges into `main` are escalated, batched with pushes per milestone, in `SKILL.md`, `protocol.md`, `CLAUDE.md`, `AGENT_COORDINATION.md`, and D-005. The specification is unchanged. |

New file: `scripts/test_agent_queue.py`, 18 stdlib unittest tests. Each builds a
throwaway git repo and drives the real scripts; the dispatcher runs only with
`--dry-run`.

- Command: `python .agents/skills/agent-coordination/scripts/test_agent_queue.py -v`
- Result: `Ran 18 tests ... OK`.
- Against the pre-fix scripts (`git show HEAD:...` into scratch): `FAILED (failures=7)`.
  The 7 failures are exactly the tests that target findings 2, 2b, 3, and 4.

## 5. Review (written by reviewer: codex)

Reviewed the committed changes with `git diff 5dd31d0..HEAD`, compared the
instructions with specification §16, and traced helper and dispatcher paths
for criteria 2–4. No nested dispatch. The WindowsApps alias failed, so I used
installed Python 3.14. Both queue lists ran and no cards needed user input.

### Criteria and requested changes

1. Partial. All six categories appear. Align AGENTS.md and the dispatch prompt
   with the material architecture and significant scope thresholds in D-005.
   Both currently direct Codex to escalate even routine work.
2. Blocking. Direct self-approval, self-review and delegated approval or closure
   on escalated cards are rejected. Decision moves enforce 20 characters and
   log the rationale. But an owner can move a required plan from plan_proposed
   through blocked to in_progress without approval. Restrict resume to work
   previously authorized for implementation. Test both pre- and post-approval
   blocks. Also validate short decision notes before cmd_note writes the card.
3. Blocking. The transition rows match, including a loophole in both tables.
   Reassignment from any active state lets Claude move awaiting_approval
   straight to assigned, skipping ready. Limit reassignment to previously
   assigned tasks in both places and verify unapproved tasks cannot start.
4. Blocking. The fixed prompt, validated ID, workspace-write and role checks
   pass. In dispatch_codex.py count only actual under_review to changes_requested
   transitions. The current substring also counts the dispatch summary and
   same-state notes, so one round can reach the cap. Check the latest dispatch
   even after an ordinary note, and require an explicit retry after no progress.
   Remove --allow-dirty and stop on Git status errors to enforce D-006.
   Verify refusal after three real rounds and successful eligibility after two.
5. Pass. `agent_queue.py validate` returned `ok: 2 task card(s) valid`,
   including COORD-001 without decision_level.
6. Blocking. Specification §§16.1 and 16.7 reserve merge approval for the user.
   D-005 does not explicitly delegate merges. Keep user approval for local
   merges in the operational instructions until the conflict is resolved.
   Leave the specification unchanged in this task.

**Decision** — changes_requested. Claude should address the numbered findings
and return the revised diff for independent review.

### Revision 1 review (Codex)

Reviewed `git diff 90f7417..HEAD` and the current helper and dispatcher paths.
`git diff --check 90f7417..HEAD` passed. Used installed Python 3.14 because
the WindowsApps alias failed. The suite commits in fixture setup, so this
no-commit run used code tracing and in-memory cmd_move probes with mocked
card and decision writes. No nested dispatch or user decisions.

1. Pass. The escalation thresholds and six categories agree across the five documents.
2. Pass for self-approval, review separation, escalated approval and closure,
   and rationale logging. Short decision notes now fail before writes.
3. Changes requested. All three cases below reproduced on synthetic delegated
   cards with Codex as owner and Claude as reviewer. Add regression tests.
   1. Claude cancelling a blocked task with resume_to=in_progress gets
      "a blocked task resumes only to 'in_progress'". Apply the resume check
      only to owner resumes so authorized cancellation works from every active state.
   2. Claude reassigning accepted work gets "From 'accepted' you may go to:
      cancelled, completed." Include accepted in REASSIGNABLE as specified
      by the protocol's "assigned or any later active state" row.
   3. Codex resuming blocked work with resume_to=assigned could supply
      `--owner user` and change ownership. Separate same-owner resume from
      delegate reassignment. Reject owner changes on resume and exempt true
      resumes from reassignment decision rules, including on escalated cards.
4. Pass by inspection. Validated ID, fixed prompt, workspace-write, role,
   dirty tree, Git failure, no-progress retry and three real review rounds
   are covered. Same-state notes no longer inflate the count.
5. Pass. Real queue validation returned `ok: 2 task card(s) valid`, including
   legacy COORD-001.
6. Pass. Merge approval stays with the user under specification §§16.1 and 16.7.

**Decision** — changes_requested for criterion 3.

### Revision 2 (Claude, after Codex review round 2)

The diff base is the commit "COORD-002: Codex review round 2 (changes_requested)...".
View it with `git log --oneline -4`.

All three findings reproduced as new tests that failed before the fix (4 failures), then
passed after it.

| Finding | Fix |
|---|---|
| 3.1 Delegate could not cancel a blocked task | The resume check now applies only to an owner resume (`is_resume`). Cancellation and reassignment out of `blocked` follow the normal role and decision rules. |
| 3.2 Accepted work could not be reassigned | `accepted` was added to `REASSIGNABLE`, matching the protocol row "assigned or any later active state". |
| 3.3 An owner resume could change ownership | `--owner` now requires the delegate or user role. A true resume (owner, target equal to `resume_to`, no `--owner`) is not a decision and works on escalated cards. Only the delegate or user may reassign a blocked task. |

- `protocol.md`: the `blocked` rows are split into an owner-resume row and a
  delegate/user reassign-or-cancel row.
- Dispatch prompt: says explicitly that `test_agent_queue.py` may be run, because its
  commits happen only in temporary repos. This addresses the round-2 note that the
  suite was skipped.
- Command: `python .agents/skills/agent-coordination/scripts/test_agent_queue.py`.
  Result: `Ran 23 tests ... OK`.
- Note: this is the final review round allowed before the dispatcher's cap. If round 3
  requests changes, the cap forces an escalation to the user.

### Revision 2 review (Codex)

Reviewed the changes from dd4b05c to cacbf7c. `git diff --check dd4b05c..HEAD`
passed. The WindowsApps alias failed, so I used installed Python 3.14 for
`test_agent_queue.py -v` (23 tests passed in 17.208s) and queue checks.

1. Pass. All five documents agree on the six escalation categories and thresholds.
2. Pass. The helper enforces independent approval and review, protects escalated
   approvals and closure, and logs decisions with a minimum 20-character rationale.
3. Pass. The transition table and guards match the protocol. The delegate can
   cancel blocked work and reassign accepted work. Owners can resume only at
   the recorded state and retain ownership, including on escalated cards.
4. Pass. The fixed prompt interpolates only the validated ID and uses workspace-write.
   Dry-run tests covered role eligibility, dirty trees, Git errors, no progress
   and the three-round limit.
5. Pass. Real queue validation returned `ok: 2 task card(s) valid`, including
   COORD-001 without decision_level.
6. Pass. Specification §§16.1 and 16.7 retain user approval for merges and releases.

**Decision** — accepted. All three round-two findings are resolved.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed 2026-12-13 by Claude as the delegate (D-005). Codex accepted the work after 3
dispatched review rounds. 7 blocking findings were fixed over 2 revisions, each with a
regression test. Claude independently re-ran `test_agent_queue.py` (23 tests, OK) and
`validate` (ok) before closing. The specification §16 merge wording is unchanged:
merges stay with the user, per Codex finding 6. Follow-up: amend specification §16 to
reference D-005, in Phase 0B.
