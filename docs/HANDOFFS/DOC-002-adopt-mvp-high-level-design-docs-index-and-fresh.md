# DOC-002: Adopt MVP high-level design, docs index and freshness lint, comment policy

Task card: [docs/AGENT_QUEUE/DOC-002.md](../AGENT_QUEUE/DOC-002.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** The user asked for three things (2026-12-14):
  1. "a simple brief comment over each section"; no comment slop.
  2. Docs that "never go stale. make that a lint", and that each agent "has the
     knowledge it needs to continue".
  3. Read and integrate their MVP high-level design, keeping the "end goal ... SAAS"
     while "building a local MVP".

  They also want to be told when owner actions such as API keys are needed.
- **Scope (included):**
  - `docs/MVP_HIGH_LEVEL_DESIGN.md` added; D-007 reconciliation in `docs/DECISIONS.md`.
  - ARCHITECTURE, PRODUCT, DATA_POLICY, and `.env.example` updated per D-007.
  - `docs/README.md` (the index), and `docs/data-sources/README.md` (the template).
  - `scripts/check_docs.py` and the `.githooks/pre-commit` hook.
  - Comment and docs-freshness rules in AGENTS.md and CLAUDE.md, the SKILL.md loop
    steps, and the handoff template.
  - ROADMAP rewritten with **Owner actions**; DEVELOPMENT_LOG condensed.
- **Explicit exclusions:** DATABASE.md content (DB-002, Codex). The design system
  (FE-001). No application code.
- **Dependencies and prerequisites:** None.
- **Relevant repository paths and documents:** As listed in scope.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** The lint's
  CLI: `python scripts/check_docs.py [--staged] [--strict]`.
- **Database implications and migrations:** None here (DB-002).
- **Data/provider permissions (if relevant):** Apify and Bright Data move from
  `denied` to `pending` per Actor or dataset (D-007). No provider is approved.
- **Error, missing-data, and failure behavior:** n/a.
- **Security, privacy, compliance requirements:** No login in the local MVP, bound to
  localhost (D-007, which follows the owner's HLD). Exposure is escalated.
- **Acceptance criteria (each one verifiable):**
  1. Every D-007 item is reflected consistently in ARCHITECTURE, PRODUCT, DATA_POLICY,
     and `.env.example`, with no contradiction left in the focused docs.
  2. `check_docs.py` fails on a broken link, a missing referenced path, an unindexed
     doc, or a missing Status line, and passes on the repository (apart from the FE-001
     placeholder, which now has a Status line).
  3. The hook runs the lint and `validate`, and blocks the commit when either fails.
  4. The comment rule and the docs rule appear in both AGENTS.md and CLAUDE.md, and the
     skill and template require **Docs updated** and a reviewer check.
  5. The owner-actions table is accurate, with no keys required before Phase 2.
- **Required tests and exact expected verification:** run `check_docs.py`, which should
  print ok. A deliberate broken link should make it fail. The coordination tests should
  still pass.
- **Commands the owner is expected to run:** n/a.
- **Branch/worktree expectations:** `claude/0C-design-direction`.
- **Approval gates and open questions for the user:** D-007 item 2 (no login in the
  local MVP) follows the HLD. The user is told explicitly so they can object.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`. The work follows the user's direct instructions.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Everything in the scope list is done.
- **Commands actually run and their results:**
  - `python scripts/check_docs.py`: ok (after FE-001 placeholder header).
  - Before the fixes, the lint found 23 errors, including 9 genuinely stale references.
  - `test_agent_queue.py`: 23 OK.
- **Docs updated:** all of the docs listed in the scope.
- **Diff:** the commit titled "DOC-002: ...".

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
