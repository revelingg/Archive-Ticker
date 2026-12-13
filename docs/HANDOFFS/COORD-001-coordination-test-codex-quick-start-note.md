# COORD-001: Coordination test: Codex quick-start note

Task card: [docs/AGENT_QUEUE/COORD-001.md](../AGENT_QUEUE/COORD-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** Prove that the Claude → Codex → Claude handoff
  works from start to finish: discovery, acknowledgement, plan, approval,
  implementation, report, and review. This is the Phase 0A exit test. The deliverable
  is small but genuinely useful: a short note, in Codex's own words, on how Codex picks
  up work. Writing it also shows whether Codex understood the protocol.
- **Background and relevant decisions:** The coordination protocol is defined in
  `.agents/skills/agent-coordination/SKILL.md` and `references/protocol.md`. Communication
  is asynchronous and file-based: the user switches between agents (see
  `docs/AGENT_COORDINATION.md` §2).
- **Scope (included):** Append one section titled `## Codex quick start` to the end of
  `docs/AGENT_QUEUE/README.md`. It should contain 4 to 8 bullets or numbered steps,
  describing how Codex finds, claims, plans, and reports on a task under this
  protocol. Also update this handoff file (sections 2 and 4) and the task card via
  the helper script.
- **Explicit exclusions:** No other files. No code, no backend or frontend scaffolding,
  no changes to the skill files, `AGENTS.md`, `CLAUDE.md`, or any other doc. No commits,
  branches, or pushes.
- **Dependencies and prerequisites:** None.
- **Relevant repository paths and documents:** `AGENTS.md`;
  `.agents/skills/agent-coordination/` (all files); `docs/AGENT_COORDINATION.md`;
  `docs/AGENT_QUEUE/README.md`.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** None.
  Markdown only.
- **Database implications and migrations:** None.
- **Data/provider permissions (if relevant):** Not applicable.
- **Error, missing-data, and failure behavior:** If anything in the protocol is unclear
  or contradictory, record it under "Ambiguities" in section 2. That is a valuable
  outcome of this test, not a failure.
- **Security, privacy, compliance requirements:** No secrets, tokens, or personal data
  in any file.
- **Acceptance criteria (each one verifiable):**
  1. `docs/AGENT_QUEUE/README.md` ends with a `## Codex quick start` section of 4 to 8
     items, and the existing content above it is unchanged.
  2. The section is accurate: every command or path it mentions exists and matches
     the skill.
  3. `git status` shows no files changed by Codex other than
     `docs/AGENT_QUEUE/README.md`, this handoff file, and `docs/AGENT_QUEUE/COORD-001.md`.
  4. The card's activity log shows Codex's own transitions: acknowledged,
     plan_proposed, and later review_requested.
  5. Section 4 includes the exact diff of `docs/AGENT_QUEUE/README.md` and the exact
     output of the `validate` command.
- **Required tests and exact expected verification:**
  `python .agents/skills/agent-coordination/scripts/agent_queue.py validate` prints
  `ok: ...`; `git diff -- docs/AGENT_QUEUE/README.md` shows additions only.
- **Commands the owner is expected to run:** `git status`; the helper's `list`,
  `show`, `move`, and `validate` commands; `git diff -- docs/AGENT_QUEUE/README.md`.
  Nothing else is needed.
- **Branch/worktree expectations:** Work on branch `claude/COORD-000-agent-coordination` in the
  current working tree. Claude will not edit files while this task is assigned to
  Codex. Do not commit.
- **Approval gates and open questions for the user:** None. The user's bootstrap
  instruction authorized this harmless documentation-only test.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:**
- **Files created / modified / deleted:**
- **Diff (or how to view it):**
- **Commands actually run and their results:**
- **Tests not run and why:**
- **Mocked / incomplete / unverified behavior:**
- **Deviations from the approved plan:**
- **Follow-up work:**

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
