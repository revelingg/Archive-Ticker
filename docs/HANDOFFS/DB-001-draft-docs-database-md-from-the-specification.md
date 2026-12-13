# DB-001: Draft docs/DATABASE.md from the specification

Task card: [docs/AGENT_QUEUE/DB-001.md](../AGENT_QUEUE/DB-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** Phase 0B needs a focused, authoritative database
  document. The specification (§16.3) assigns `docs/DATABASE.md` to Codex as drafter,
  with Claude reviewing the product implications. Later backend tasks (Alembic migrations,
  SQLAlchemy models) will implement against this document, so it must be precise enough
  to build from, and honest about what the specification leaves open.
- **Background and relevant decisions:** The repository has no application code yet. The
  product is named Archive Ticker (D-003), and identifiers use `archive_ticker`. The
  planned stack is PostgreSQL, SQLAlchemy and Alembic (specification §8.1). The product is
  evidence-first: raw signals are kept separate, history is never overwritten, and
  provenance is mandatory (specification §1.2, §6.1, §25).
- **Scope (included):** Replace the placeholder `docs/DATABASE.md` with a draft covering:
  1. Purpose and principles: append-only observations, provenance, missingness, and
     workspace scoping. Cite the specification sections.
  2. An entity inventory grouped by domain (identity and workspaces, catalog and
     knowledge graph, sources and evidence, measurements and scores, discovery,
     monitoring, operations). Give each table one line of purpose.
  3. For each table in specification §7.1: columns with types, nullability, keys,
     uniqueness and check constraints, important indexes, and the foreign-key `ON DELETE`
     behavior. Where the specification is silent, mark the choice as
     **Proposed (Codex)** rather than presenting it as decided.
  4. A relationships diagram (Mermaid `erDiagram`) of the core entities.
  5. Workspace scoping: which tables are global (the shared catalog) and which are
     workspace-scoped, and how isolation is enforced.
  6. Migration rules: Alembic only; never edit applied migrations; data migrations are
     separate; naming; review requirements.
  7. Data-semantics rules relevant to storage. Distinct metric types; units; UTC
     timestamps; `observed_at` versus `collected_at`; how missing values are stored
     (NULL versus 0); fixture/seed labelling.
  8. **Open questions:** a numbered list of decisions the specification leaves open or
     gets inconsistent. Flag each as routine (Claude can decide) or as escalation
     material (an architecture or security change).
- **Explicit exclusions:** No code, no SQLAlchemy models, no Alembic files, no
  `backend/` changes. No edits to `docs/SPECIFICATION.md` or any file other than
  `docs/DATABASE.md`, this handoff, and the DB-001 card. Do not decide authentication
  provider details: mark them as open questions.
- **Dependencies and prerequisites:** None.
- **Relevant repository paths and documents:** `docs/SPECIFICATION.md`:
  - §1.2 (principles);
  - §2.1–2.2 (MVP scope);
  - §6 (trend measurement, raw signals);
  - **§7 (database design: the primary source)**;
  - §13 (security);
  - §24.4 (users and workspaces);
  - §24.7 (raw source records and evidence);
  - §24.8 (normalization and deduplication);
  - §24.12 (observation and metric model);
  - §24.19 (persistence layer);
  - §25 (non-negotiable rules).

  Also `docs/DECISIONS.md`.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** The output is
  Markdown only. Table and column names use `snake_case`.
- **Database implications and migrations:** This task documents the intended design. It
  creates no migrations.
- **Data/provider permissions (if relevant):** Do not assume any provider is approved.
  The schema must be able to represent approval status (see `data_sources`).
- **Error, missing-data, and failure behavior:** Document how ingestion-run failures and
  partial data are represented (`ingestion_runs`, data-quality flags).
- **Security, privacy, compliance requirements:** Identify personal data (users,
  `source_records` authors and handles) and the retention and minimization rules from
  §13. Raw payload storage must respect provider terms; flag this as a policy dependency
  on `docs/DATA_POLICY.md`.
- **Acceptance criteria (each one verifiable):**
  1. Every table named in specification §7.1 appears in `docs/DATABASE.md`, or is
     explicitly marked as deferred with a reason.
  2. Every column or constraint that is not stated in the specification is labelled
     **Proposed (Codex)**.
  3. Observations are append-only. The document states how corrections and
     re-collections are stored without overwriting history.
  4. The distinct signal types from §6.1 (search interest, discussion, views, saves,
     listings, sales, prices) can be represented without being merged into one metric.
  5. Workspace-scoped versus global tables are listed explicitly.
  6. It includes an Open questions section, with each item classified as routine or
     escalation.
  7. `git status` shows changes only to `docs/DATABASE.md`, this handoff, and
     `docs/AGENT_QUEUE/DB-001.md`.
- **Required tests and exact expected verification:** Run
  `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`, which
  should print ok. Check every §7.1 table name against the document; list the check
  in section 4.
- **Commands the owner is expected to run:** `git status`, `git diff --stat`, and the
  helper's `validate`.
- **Branch/worktree expectations:** `claude/0B-project-foundation`, in the current
  working tree. Claude does not edit files while Codex runs. Codex does not commit.
- **Approval gates and open questions for the user:** None for drafting. Any open
  question classified as escalation will be brought to the user by Claude.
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
