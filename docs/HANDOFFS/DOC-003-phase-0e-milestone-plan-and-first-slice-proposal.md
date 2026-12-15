# DOC-003: Phase 0E milestone plan and first-slice proposal

Task card: [docs/AGENT_QUEUE/DOC-003.md](../AGENT_QUEUE/DOC-003.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** Phase 0E ("start 0E"). A milestone plan, and the
  first vertical slice proposed for the owner's approval (HLD: "Propose a bounded first
  vertical slice ... for owner approval before broad implementation").
- **Scope (included):**
  - `docs/ROADMAP.md`, rewritten: milestones M1–M5 with outcome, deliverables,
    dependencies, owner, acceptance, tests, and risks; later milestones M6–M9; the
    slice proposal with provider options A and B; the approval list; owner actions.
  - The **BE-001 handoff brief** (held at `awaiting_approval` for the owner).
- **Explicit exclusions:** no code, and no approval of BE-001 (that is the owner's).
- **Acceptance criteria (each one verifiable).** *Codex judges these:*
  1. M1–M5 are feasible in this order. The dependencies are complete; nothing in M1
     needs M3 or later.
  2. The BE-001 brief is implementable as written against DATABASE.md v3 and
     API_CONTRACTS v1, and the table list is self-consistent (no foreign key to a
     table that isn't created).
  3. The network constraint, and its workaround (Claude runs the commands that need
     the network), is workable for Codex.
  4. Provider A (manual Trends CSV) fits DATA_POLICY and the observation model
     (`signal_family = search_interest`, `value_nature = normalized`, comparison group
     recorded).
  5. `check_docs.py` passes.
- **Branch/worktree expectations:** `claude/0E-roadmap-slice`.
- **Approval gates and open questions for the user:** the Approval list in ROADMAP.md.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: a planning document.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Wrote ROADMAP v2 and the BE-001 brief. Checked the local tooling: Docker 29.10, Compose v5.8, Node 26, and Python 3.14 are installed.
- **Docs updated:** ROADMAP.md. `check_docs.py`: ok.

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
