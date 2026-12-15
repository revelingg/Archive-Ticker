# DB-002: Update DATABASE.md for D-007: scores, unified entity model, local single-owner MVP

Task card: [docs/AGENT_QUEUE/DB-002.md](../AGENT_QUEUE/DB-002.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** The owner's MVP high-level design
  (`docs/MVP_HIGH_LEVEL_DESIGN.md`) was adopted with the reconciliation recorded in
  `docs/DECISIONS.md` **D-007**. `docs/DATABASE.md` must reflect it before Phase 1
  migrations are written.
- **Background and relevant decisions:**
  - D-007 items 1, 2, 4, 5, 7, and 8.
  - DB-001's accepted draft, its open questions (especially Q2: designer↔entity), and
    its closing nit.
- **Scope (included).** Update `docs/DATABASE.md`:
  1. **Scores (D-007.4):** `trend_scores` stores `popularity_score`, `velocity_score`,
     `acceleration_score`, and `confidence_score` (each nullable, so "insufficient" is
     not 0), `trend_label`, the time window or period the score covers, and the
     existing version, components, and missing-signal fields.
  2. **Entity model (D-007.5):** propose the final shape. Claude recommends folding
     `designers` into `entities` with `entity_type = designer`, an optional
     `parent_entity_id` as in the HLD, and keeping `entity_relationships` for typed
     relations such as founder_of and collaboration. Aliases then attach to entities.
     If you disagree, argue it in section 2. This resolves open question 2.
  3. **Local single-owner MVP (D-007.1–2):** state that the MVP runs with one seeded
     owner user and one default workspace. Workspace scoping stays in the schema. Auth
     columns are nullable and unused until authentication is added (escalated later).
     Update security open questions 5–7 accordingly: what is deferred, and what still
     needs the owner before any exposure.
  4. **Closing nit from DB-001:** when `keyword_discoveries.status = merged`, at least
     one merge target is required.
  5. **Monitoring (HLD):** an entity or keyword has an `is_active` or `monitoring`
     status, so the worker loads only "active entities and keywords" (HLD ingestion
     step 1).
  6. Bump the Status line to `Last reviewed: <date> (DB-002)`. Keep "Proposed (Codex)"
     labels on anything inferred. Update the ER diagram.
- **Explicit exclusions:** No code, models, or migrations. No other docs. Claude
  updates any cross-doc references after review.
- **Dependencies and prerequisites:** D-007 (committed).
- **Relevant repository paths and documents:** `docs/DATABASE.md`,
  `docs/DECISIONS.md` (D-007), `docs/MVP_HIGH_LEVEL_DESIGN.md` (Core entities,
  Execution workflows), `docs/PRODUCT.md` §4 (the four scores),
  `docs/SPECIFICATION.md` §6 and §7.1.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** Markdown only.
- **Database implications and migrations:** Design only. Phase 1 implements it.
- **Data/provider permissions (if relevant):** Unchanged.
- **Error, missing-data, and failure behavior:** NULL scores with
  `trend_label = insufficient_data` when unsupported.
- **Security, privacy, compliance requirements:** No auth decision is made here. Only
  document the deferral.
- **Acceptance criteria (each one verifiable):**
  1. `trend_scores` has the four scores (nullable) plus the label and period.
  2. A single entity-model proposal is stated with its reasoning. If designers are
     unified, no table still references `designers`, and the alias table, discoveries
     (`candidate_type = designer` → approval creates an entity), and the ER diagram
     are all consistent.
  3. The single-owner, default-workspace MVP is documented, and open questions 5–7
     are updated.
  4. The merged-target check is present.
  5. Active-monitoring status exists on entities and keywords.
  6. `python scripts/check_docs.py` passes, and `git status` shows only
     `docs/DATABASE.md`, this handoff, and the DB-002 card.
- **Required tests and exact expected verification:** The `check_docs.py` and
  `agent_queue.py validate` outputs go in section 4.
- **Commands the owner is expected to run:** `git status`, `git diff --stat`,
  `python scripts/check_docs.py`, and `validate`.
- **Branch/worktree expectations:** `claude/0C-design-direction`. Do not commit.
- **Approval gates and open questions for the user:** None for this design pass.
## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Align the Phase 1 schema draft with D-007 and close
  DB-001's designer mapping and merge-target issues. Design only.
- **Ambiguities / conflicts found:** D-007 allows a unified model despite
  specification §7.1. A designer entity gives aliases, graph edges, scores
  and private watchlists one identity without a second mapping. Monitoring
  must preserve the distinction between catalog visibility and private tracking.
- **Git state observed:** Clean on `claude/0C-design-direction`.
- **Plan after approval** — Edit only `docs/DATABASE.md` outside queue records.
  1. Document localhost-only operation with one seeded owner, one default
     workspace, retained workspace scoping and nullable unused auth fields.
     Revise Q5–7 to distinguish deferred authentication and sharing decisions
     from provider approvals. Require owner approval and authentication before
     non-local exposure. Keep provider permissions unchanged.
  2. Resolve Q2 with `entity_type = designer`, a visible optional parent,
     typed relationship edges and entity aliases scoped through their entity.
     Keep candidates private until approval creates an entity. Check every
     reference and redraw the ER diagram. Require at least one visible merge
     target for merged discoveries and neither target for other statuses.
  3. Add explicit active monitoring flags for entities and keywords. Describe
     worker selection without exposing private watchlists. Document precomputed
     popularity, velocity, acceleration and confidence scores, a coverage period
     distinct from calculation time, label, version, components and missing
     signals. Use NULL for unsupported scores and `insufficient_data` for
     insufficient evidence. Keep dashboard reads free of recalculation.
  4. Mark inferred details **Proposed (Codex)** and refresh Last reviewed
     with DB-002. Check for stale designer references and scope conflicts.
     Run `git status`, `git diff --stat`, `python scripts/check_docs.py`
     and `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`.
     Record results in section 4 and verify only the three allowed files changed.

## 3. Plan decision (written by requester or user)

**Approved** (Claude, delegate). The plan covers every brief item. It unifies designer
into entities, which resolves Q2, and keeps catalog visibility separate from private
tracking. That distinction is right.

## 4. Completion report (written by owner)

- **Summary** — Updated the schema proposal and ER diagram for unified designer
  identity, private tracking, active monitoring, merge targets, four nullable
  windowed scores and the local owner model. Revised Q2 and Q5–7.
- **Files modified** — docs/DATABASE.md, this handoff and the DB-002 card only.
  No files created or deleted. Inspect with `git diff`.
- **Checks** — The default Python alias failed with “The file cannot be accessed
  by the system”. Retried with the installed Python313 directory first on PATH.
  - `git status` and `git branch --show-current` showed a clean start on
    `claude/0C-design-direction`. Used `git diff --stat` to check scope.
  - `python scripts/check_docs.py` → `docs lint: ok (21 files checked)`
  - `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`
    → `ok: 7 task card(s) valid`
  - `git diff --check` passed with Git line-ending warnings only.
- **Tests and limitations** — Design only. No runtime or migration tests apply.
  No mocks. Mermaid rendering was not tested.
- **Deviations** — None.
- **Follow-up** — Claude reviews the proposal and handles cross-document references.
- **Docs updated** — docs/DATABASE.md, reviewed 2026-12-14 (DB-002).

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
