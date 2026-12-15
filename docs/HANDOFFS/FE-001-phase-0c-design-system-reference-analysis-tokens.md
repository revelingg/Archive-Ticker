# FE-001: Phase 0C design system: reference analysis, tokens, sitemap, wireframes, components

Task card: [docs/AGENT_QUEUE/FE-001.md](../AGENT_QUEUE/FE-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** Phase 0C ("lets move onto phase 0C"). The
  specification §10.5 requires a reference analysis, tokens, a sitemap, wireframes,
  components, responsive rules, and a fixture strategy before any frontend
  implementation.
- **Background and relevant decisions:** D-007 (local MVP, four scores,
  entity-centric API). The HLD's REST endpoints.
- **Scope (included):** `docs/FRONTEND_DESIGN_SYSTEM.md`, written in full.
- **Explicit exclusions:**
  - No frontend code or prototype. The fixture prototype is a later FE task.
  - The chart palette is finalized when the charts are built.
- **Dependencies and prerequisites:** D-007. DB-002 is in progress; the component data
  needs reference its scores.
- **Relevant repository paths and documents:** the doc itself, PRODUCT.md §5
  workflows, MVP_HIGH_LEVEL_DESIGN.md (Core REST API), and DATABASE.md.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** §6
  "Component inventory: data it needs" is the frontend's input to Phase 0D.
- **Database implications and migrations:** None.
- **Data/provider permissions (if relevant):** Imagery is used only with known rights.
  Fixtures are visibly labelled.
- **Error, missing-data, and failure behavior:** Every component lists its empty,
  stale, error, and insufficient states.
- **Security, privacy, compliance requirements:** n/a.
- **Acceptance criteria (each one verifiable):**
  1. The reference analysis cites observed values only, and states its limits.
  2. The tokens are complete (color, type, space, grid, shape, motion) and the fonts
     are openly licensed.
  3. The sitemap routes map to the HLD endpoints. Every PRODUCT.md workflow (W1–W7)
     has a page.
  4. The component inventory's data needs are satisfiable by DATABASE.md, with any
     gaps named. *Codex judges this as backend lead.*
  5. Missing, zero, stale, and fixture states are distinguishable everywhere.
  6. `check_docs.py` passes.
- **Required tests and exact expected verification:** a read-through, plus the lint.
- **Commands the owner is expected to run:** n/a.
- **Branch/worktree expectations:** `claude/0C-design-direction`.
- **Approval gates and open questions for the user:** F1 (approve the visual
  direction) and F2 (light theme only). Claude asks the owner. This is not an
  escalation category, but the look and feel is the owner's call per the owner guide.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: a design document per specification §10.5.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Wrote the design system. The reference was analysed from the raw page
  source and the theme CSS (`curl`; the fetch tool's markdown conversion had dropped
  the CSS).
- **Commands actually run and their results:** `check_docs.py`: ok.
- **Docs updated:** FRONTEND_DESIGN_SYSTEM.md (new content).

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
