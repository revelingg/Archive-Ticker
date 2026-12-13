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

- **Restated outcome:** Give Codex a short pickup guide and exercise the shared queue through Claude's review.
- **Ambiguities / conflicts found:** The brief requires no further user approval for scope.
  The card still requires Claude or the user to approve the plan in section 3.
- **Git state observed (branch, `git status` summary):** Clean working tree on
  `claude/COORD-000-agent-coordination` at pickup.
- **Plan (files, steps, tests, risks):**
  1. After approval, append `## Codex quick start` with six steps to
     `docs/AGENT_QUEUE/README.md` covering discovery, assignment checks,
     acknowledgement, planning, approval and reporting.
  2. Check paths and commands against the skill and helper. Inspect
     `git diff -- docs/AGENT_QUEUE/README.md` for accidental edits to existing text
     or line endings. Check `git status` for changes outside the three allowed files.
  3. Run `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`.
     Include its exact output and the README diff in section 4, then use the helper
     to move `docs/AGENT_QUEUE/COORD-001.md` to `review_requested` and validate again.

## 3. Plan decision (written by requester or user)

Approved by the user, recorded by Codex. “Approve the plan and proceed.”

## 4. Completion report (written by owner)

- **Summary:** Appended six steps for Codex pickup through review.
- **Files created / modified / deleted:** Modified the queue README, COORD-001 card
  and this handoff only. No files created or deleted.
- **Diff** from `git -c safe.directory=C:/dev/Archive-Ticker -c diff.suppressBlankEmpty=true diff -- docs/AGENT_QUEUE/README.md`

```diff
diff --git a/docs/AGENT_QUEUE/README.md b/docs/AGENT_QUEUE/README.md
index 18be970..a28c00d 100644
--- a/docs/AGENT_QUEUE/README.md
+++ b/docs/AGENT_QUEUE/README.md
@@ -13,3 +13,20 @@ python .agents/skills/agent-coordination/scripts/agent_queue.py list --all

 For the protocol, see `docs/AGENT_COORDINATION.md` and
 `.agents/skills/agent-coordination/SKILL.md`.
+
+## Codex quick start
+
+1. Read `AGENTS.md` and the coordination skill. Run `git status` and
+   `git branch --show-current`. Stop if someone else's edits overlap your task.
+2. Run `python .agents/skills/agent-coordination/scripts/agent_queue.py list --mine codex`.
+   Run the same helper with `validate`, then `show <ID>` and read the linked handoff.
+3. To claim work, confirm the card is still `assigned` to Codex. Use the helper with
+   `move <ID> acknowledged --actor codex --note "..."`. Record the outcome you
+   understand, open questions and Git state in handoff section 2.
+4. Add files, steps, tests and risks to section 2. If a plan is required, move to
+   `plan_proposed` and wait for the requester or user to move it to `in_progress`.
+   With `plan_required: false`, Codex can move directly to `in_progress`.
+5. Implement only the agreed scope. Run the required checks and inspect the diff.
+   If scope must change, move to `blocked` and explain what decision is needed.
+6. In section 4, record changes, commands, actual results, skipped tests and limitations.
+   Move to `review_requested`, validate the queue and tell the user how to start review.
```

- **Commands actually run and their results:** Used the installed Python 3.14
  interpreter because the WindowsApps alias was inaccessible. Used a command-local
  Git safe.directory setting because the sandbox account differs from the owner.
  `git status --short` showed only the three files above. The helper's
  `list --mine codex` and `show COORD-001` confirmed assignment. The card log
  records the successful moves and user approval.
  `python .agents/skills/agent-coordination/scripts/agent_queue.py validate` printed

```text
ok: 1 task card(s) valid
```

- **Tests not run and why:** None required beyond documentation and queue checks.
- **Mocked / incomplete / unverified behavior:** Claude's review remains pending.
- **Deviations from the approved plan:** None.
- **Follow-up work:** Claude to review. The user wants Claude to exercise judgment
  on routine handoffs and document decisions for later review, escalating major
  structural changes. Track any protocol or helper changes separately from this test.

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):** I ran `git diff` and `git diff --numstat`
  on all three changed files, `git diff --check`, `git status --short`, `file` on the README
  (ASCII, LF, trailing newline), and `agent_queue.py validate` (`ok: 1 task card(s) valid`).
  I also ran `--help` on each subcommand the new section mentions. Everything was run by
  Claude independently on 2026-12-13.
- **Acceptance criteria, one by one:**
  1. PASS. The README ends with `## Codex quick start`, which has 6 items (4 to 8 were
     allowed). `git diff -U0` shows no removed lines, so the existing content is unchanged.
  2. PASS. Every command and path mentioned exists and matches the skill: `list --mine codex`,
     `validate`, `show <ID>`, `move <ID> acknowledged --actor codex`, `plan_required: false`
     leading to `in_progress`, and the `blocked` route for scope changes.
  3. PASS. `git status` shows only `docs/AGENT_QUEUE/README.md`, `docs/AGENT_QUEUE/COORD-001.md`,
     and this handoff file as modified.
  4. PASS. The card log shows Codex's own transitions: `acknowledged`, `plan_proposed`, and
     `review_requested`. The plan approval was correctly recorded as
     `user (recorded by codex)`, quoting the user.
  5. PASS. Section 4 contains the exact README diff and the exact `validate` output.
- **Findings (blocking / non-blocking):** No blocking findings. Non-blocking:
  - (a) Requester error: the card's `branch:` field was left empty even though the brief
    named a branch. I will fix this in the helper by recording the branch automatically.
  - (b) Quick-start step 6 ("tell the user how to start review") will need updating
    when the delegated-autonomy protocol lands (COORD-002).
  - (c) Codex reported that its sandbox runs under a different Windows account. That
    forced it to use `git -c safe.directory=...`, and the WindowsApps `python` alias was
    inaccessible. This is useful input for evaluating automated invocation.
- **Decision:** accepted

## 6. Closure (written by user, or recorded on the user's behalf)

Closed 2026-12-13. The user instructed: "Review and accept COORD-001 if it meets the
acceptance criteria", and authorized Claude to make "task closure decisions". Phase 0A
end-to-end test: **passed** (see `docs/AGENT_COORDINATION.md` §7).
