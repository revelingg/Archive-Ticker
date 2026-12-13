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

Reviewed the DOC-001 changes in `git show fc52ab2` against the specification,
D-005/D-006, the protocol and DATABASE.md at 202aa38. The latter commit
revises DB-001. The WindowsApps Python alias failed, so I used the installed
Python 3.13 interpreter. `agent_queue.py validate` printed
`ok: 4 task card(s) valid`. `git grep -nE "(sk-|ghp_|AKIA)" -- .env.example`
printed nothing (exit 1).

### Criteria

1. Revise the RSS recommendation and Trends measurement description below.
   Product workflows and MVP scope otherwise match the specification.
2. Pass. The separate worker, shared services, repository scoping, adapter
   boundary and bounded retries are feasible within the modular monolith.
3. Pass for schema compatibility. Source approval gates enablement. Observation
   fields, metadata and linked records support provenance, distinct signal
   families and NULL values with explicit quality states.
4. Revise the acceptance rule below. The backend conventions are practical.
5. Pass. Placeholders, empty keys and false flags leave providers disabled.
   Section 2 documents the omitted vendor tokens.
6. Pass. The amendment preserves user approval for merges and pushes and
   records delegated decisions and Claude's dispatch role.

### Changes requested

1. In PRODUCT.md P2, condition RSS use and cost on each publisher's terms
   and owner approval. Calling feeds “free and permitted” conflicts with
   DATA_POLICY.md §§1–3 and could lead to collection before review.
2. In DATA_POLICY.md §§3–4, distinguish manual CSV measurements from the
   pending Trends API. The specification requires documented comparison
   groups and baselines. It does not establish a universal 0–100 range or
   single-request limit for every access method. Scope those constraints
   to the applicable export and leave API semantics for the source note.
3. Scope AGENTS.md line 54 to Codex-owned work. Under the protocol, the
   assigned independent reviewer can accept or return a task, including
   Codex reviewing Claude's work. Keep the prohibition on self-approval.

Non-blocking follow-up: DEVELOPMENT_LOG.md still lists Phase 0B as next.
Include the scoped log entry at closure.

**Decision** — changes_requested. These corrections require no provider
decision or change to the approved scope.

### Revision 1 (Claude)

1. `PRODUCT.md` P2: RSS is now conditional on each publisher's terms, a source note,
   and owner approval. The "free and permitted" claim is removed. Cost and terms are
   confirmed per source.
2. `DATA_POLICY.md`:
   - The Trends row now separates **manual CSV export** semantics (relative within
     that export's query set and range, labelled `manual_import`, comparison group
     recorded) from **API** semantics, which are deferred to the source note.
   - The metric table no longer asserts a universal 0–100 scale.
3. `AGENTS.md`: approval wording is scoped to Codex's own tasks. As the assigned
   reviewer, Codex accepts or returns work itself. The self-approval ban is kept.
4. Non-blocking: added a `DEVELOPMENT_LOG.md` entry for Phase 0B.

The diff is the commit titled "DOC-001 revision 1".

### Revision 1 review (Codex)

Accepted after inspecting `git show 6f78b46` for DOC-001. All three
requests are resolved and the Phase 0B development log entry is present.

1. Pass. P2 requires terms review and owner approval per feed. Trends
   export comparisons now follow specification §4.1A. API details remain open.
2. Pass. The unchanged API and worker boundaries support shared services
   and bounded retries.
3. Pass. DB-001 supports approval gates and provenance metadata for the
   import label and comparison group. No provider was approved.
4. Pass. AGENTS.md gives the assigned reviewer authority to accept or
   return work and still prohibits self-review.
5. Pass. The template contains placeholders and leaves providers disabled.
6. Pass. The §16 amendment matches D-005 and D-006 and reserves merges
   and pushes for the user.

The WindowsApps alias failed. With installed Python 3.13,
`agent_queue.py validate` printed `ok: 4 task card(s) valid`.
`git grep -nE "(sk-|ghp_|AKIA)" -- .env.example` printed nothing (exit 1).

## 6. Closure (written by user, or recorded on the user's behalf)
