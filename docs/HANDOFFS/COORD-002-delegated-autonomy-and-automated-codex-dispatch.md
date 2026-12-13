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

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
