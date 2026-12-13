# DOC-001: Phase 0B focused docs: product, architecture, data policy, agent instructions

Task card: [docs/AGENT_QUEUE/DOC-001.md](../AGENT_QUEUE/DOC-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** Phase 0B (user: "proceed ... then start Phase
  0B"). The specification needs focused, authoritative documents so that later tasks
  can build against them. Codex reviews them, as the specification §16.3 assigns
  Codex to validate the backend detail in ARCHITECTURE and the technical handling in
  DATA_POLICY.
- **Background and relevant decisions:** D-001 to D-006. DB-001 (Codex's
  `DATABASE.md`) is in progress in parallel; DATA_POLICY provider states are aligned to
  its `approval_status`.
- **Scope (included):**
  - New content in `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, and `docs/DATA_POLICY.md`.
  - A new `.env.example`.
  - Expanded `AGENTS.md` and `CLAUDE.md`.
  - An amendment note at the top of specification §16 referencing D-005 and D-006.
  - `docs/ROADMAP.md` and `docs/DEVELOPMENT_LOG.md`.
- **Explicit exclusions:**
  - `docs/FRONTEND_DESIGN_SYSTEM.md` belongs to Phase 0C (it needs the reference-site
    inspection).
  - `docs/API_CONTRACTS.md` belongs to Phase 0D (it is agreed with Codex).
  - No code, and no change to `docs/DATABASE.md` (DB-001).
- **Dependencies and prerequisites:** None. DB-001 and DOC-001 touch disjoint files.
- **Relevant repository paths and documents:** As listed in scope.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** Markdown only.
- **Database implications and migrations:** None.
- **Data/provider permissions (if relevant):** DATA_POLICY records **every provider as
  pending or denied**. Approval is an owner-only escalation.
- **Error, missing-data, and failure behavior:** n/a.
- **Security, privacy, compliance requirements:** `.env.example` contains placeholders
  only. Scraping-vendor tokens are deliberately omitted.
- **Acceptance criteria (each one verifiable):**
  1. PRODUCT, ARCHITECTURE, and DATA_POLICY are consistent with the specification. Any
     deviation is stated explicitly.
  2. ARCHITECTURE backend modules, runtime processes, and rules are technically sound.
     This is Codex's judgment as the backend lead.
  3. DATA_POLICY metric semantics, provenance fields, and the approval flow can be
     implemented against `docs/DATABASE.md` (including DB-001's revisions).
  4. The AGENTS.md backend conventions are ones Codex can follow, with no
     contradictions with the skill or the specification.
  5. `.env.example` has no real secrets, and every provider is disabled.
  6. The specification §16 amendment matches D-005 and D-006, including merges
     remaining with the user.
- **Required tests and exact expected verification:** Read-through review.
  `agent_queue.py validate` prints ok. Run
  `git grep -nE "(sk-|ghp_|AKIA)" -- .env.example` and expect no output.
- **Commands the owner is expected to run:** n/a (Claude is the owner).
- **Branch/worktree expectations:** `claude/0B-project-foundation`.
- **Approval gates and open questions for the user:** PRODUCT.md §9 lists P1–P5. P1
  (the search source), P2 (the discussion source), and P3 (auth) are escalations that
  Claude will bring to the user.
## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:** Write the Phase 0B focused documents.
- **Ambiguities / conflicts found:** Specification §15 lists `APIFY_API_TOKEN` and
  `BRIGHT_DATA_API_TOKEN`. I omitted them from `.env.example` because DATA_POLICY
  denies those vendors. This is a routine, logged deviation.
- **Git state observed:** `claude/0B-project-foundation`, clean before the edits.
- **Plan:** `plan_required: false`. This is documentation drafted from the specification.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** The focused documents are written. The repository audit follows.
- **Repository audit (verified 2026-12-13):**
  - **Implemented:**
    - The agent coordination tooling: the skill, the queue helper, the dispatcher,
      and 23 passing tests.
    - The documentation set.
    - `.gitignore`.
  - **Placeholders:** `docs/FRONTEND_DESIGN_SYSTEM.md` (Phase 0C) and
    `docs/API_CONTRACTS.md` (Phase 0D).
  - **Empty:** `backend/` and `frontend/` contain no files. Git does not track the
    empty folders, so they exist only locally.
  - **Not present yet:**
    - application code, dependency manifests, and tests;
    - Docker Compose;
    - CI;
    - `docs/data-sources/`.
  - **Mocks/fixtures:** none.
  - **Risks:**
    - Every MVP data source needs owner action: an application or approval (P1, P2).
    - The Google Trends API is an alpha with tester-only access.
    - Reddit's commercial terms are restrictive.
    - Sandbox quirks: Codex's sandbox runs under a different Windows account
      (safe.directory) and the WindowsApps `python` alias is inaccessible. Neither
      is blocking.
- **Files created / modified / deleted:**
  - Modified: `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DATA_POLICY.md`,
    `AGENTS.md`, `CLAUDE.md`, `docs/SPECIFICATION.md` (the §16 note only), and
    `docs/ROADMAP.md`.
  - Created: `.env.example`.
- **Diff:** `git show HEAD`, the commit titled "DOC-001: ...".
- **Commands actually run and their results:** `git check-ignore .env.example`: not
  ignored, so it is tracked. `validate`: ok.
- **Tests not run and why:** These are documentation-only changes.
- **Mocked / incomplete / unverified behavior:** The Mermaid diagram in ARCHITECTURE
  was not rendered.
- **Deviations from the approved plan:** The vendor tokens were omitted; see
  section 2.
- **Follow-up work:** Phase 0C (the design system), and Phase 0D (API contracts, with
  Codex).

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
