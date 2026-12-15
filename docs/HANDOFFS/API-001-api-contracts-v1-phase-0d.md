# API-001: API contracts v1 (Phase 0D)

Task card: [docs/AGENT_QUEUE/API-001.md](../AGENT_QUEUE/API-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** Phase 0D ("start 0D"). Agree the API contract
  before any implementation, so that the frontend and backend build against one shape.
  The specification §16.3 has Claude draft and Codex validate it.
- **Background and relevant decisions:** D-007 (local MVP, entity-centric HLD API,
  internal jobs, precomputed reads), D-008 (no login), DATABASE.md v2, and
  FRONTEND_DESIGN_SYSTEM §6 (its data needs and gaps).
- **Scope (included):** `docs/API_CONTRACTS.md` v1. Also the cross-reference updates in
  ARCHITECTURE (A4) and FRONTEND_DESIGN_SYSTEM (the data-gaps note).
- **Explicit exclusions:** no code. No DATABASE.md edits in this task: any schema change
  the review finds becomes a Codex DB task.
- **Dependencies and prerequisites:** DB-002 and FE-001, both accepted.
- **Relevant repository paths and documents:** API_CONTRACTS.md, DATABASE.md,
  FRONTEND_DESIGN_SYSTEM.md §4–§7, and MVP_HIGH_LEVEL_DESIGN.md (Core REST API).
- **Interfaces / API contracts / schemas / expected inputs and outputs:** this task's
  subject.
- **Database implications and migrations:** see API_CONTRACTS §8, questions 2–3.
- **Data/provider permissions (if relevant):** `excerpt_withheld` honors provider
  display rules.
- **Error, missing-data, and failure behavior:** §2 (errors) and §1 (null vs 0).
- **Security, privacy, compliance requirements:** No login (D-008). `request_id` is in
  errors. Sanitized `error_summary`.
- **Acceptance criteria (each one verifiable).** *Codex judges these as backend lead.*
  1. Every **[slice]** endpoint can be implemented against DATABASE.md v2. Name any gap.
  2. Every HLD Core REST endpoint is present, or its deviation is explained. The HLD's
     PATCH /discoveries is extended with an `action` discriminator.
  3. The null/zero/quality semantics match DATABASE.md, and superseded observations are
     excluded.
  4. The error envelope, pagination, sort, and filter conventions are implementable in
     FastAPI and consistent across endpoints.
  5. Answers to the §8 open questions, with a recommendation for each.
  6. `check_docs.py` passes.
- **Required tests and exact expected verification:** a read-through, plus the lint.
- **Commands the owner is expected to run:** n/a.
- **Branch/worktree expectations:** `claude/0D-api-contracts`.
- **Approval gates and open questions for the user:** none expected. These are routine
  contract decisions under D-005.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: contract drafting per specification §16.3.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Wrote API_CONTRACTS v1:
  - conventions, errors, pagination, and shared schemas;
  - all MVP endpoints, with the slice subset marked;
  - discovery actions (approve, reject, needs_review, edit, merge, link);
  - compatibility rules and generated types;
  - 5 open questions for Codex.
- **Docs updated:** API_CONTRACTS.md, ARCHITECTURE.md (A4), and
  FRONTEND_DESIGN_SYSTEM.md (gap resolutions). `check_docs.py`: ok.

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
