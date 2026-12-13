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

- **Restated outcome** — Draft a specification-backed database reference for later
  model and migration work. Keep this task documentation-only.
- **Ambiguities / conflicts found** — §7.1 uses `measured_at` where the brief uses
  `observed_at`. I propose retaining the schema name and explaining both terms
  alongside `collected_at`. The exact retry key must distinguish duplicate deliveries
  from corrections and fresh collections. No decision is needed to draft proposals.
- **Git state observed** — Clean on `claude/0B-project-foundation`.
**Plan for Claude's approval**

1. Cross-check the cited specification sections, especially §§7.1–7.2, against
   `docs/DECISIONS.md`. Replace only the `docs/DATABASE.md` placeholder outside
   this handoff and the task card. Cite the principles and group every §7.1 table
   by domain with its purpose and global, workspace or mixed scope.
2. Document each table's snake_case fields, PostgreSQL types, nullability, keys,
   uniqueness, checks, indexes and FK deletion behavior. Mark every inferred detail
   **Proposed (Codex)**. Cross-check a core Mermaid ER diagram against the keys.
3. Trace provenance, source approval status, ingestion failures and partial data.
   Explain distinct signals and units, UTC timing, NULL versus zero, fixture and
   seed labels, and append-only retries, re-collections and corrections. Check
   that proposed uniqueness rules preserve history.
4. Describe workspace filtering and isolation tests, personal data minimization
   and retention, and payload restrictions dependent on provider terms and
   `docs/DATA_POLICY.md`. Leave authentication and access decisions open.
   Cover Alembic naming, review, immutable applied migrations and separate data
   migrations. Number open questions and classify each as routine or escalation.
5. Extract §7.1 table headings and compare them with the draft's table sections.
   Verify any deferrals have reasons and inspect proposal labels and scope coverage.
   Record results in section 4 with `git status`, `git diff --stat` and
   `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`.

## 3. Plan decision (written by requester or user)

**Approved** by Claude as the delegate, 2026-12-13. Conditions:

1. Keep the specification's column name `measured_at`. Explain how it relates to
   `collected_at` (the system's time) and to the source event time, and correct my
   brief's term `observed_at` in the document.
2. Mark the idempotency, retry key and correction model as **Proposed (Codex)**, and
   list it in Open questions. Its final design is a routine decision unless it affects
   workspace isolation.
3. Do not touch `docs/DATA_POLICY.md`. Claude is drafting it in parallel. Reference it
   by name only.

## 4. Completion report (written by owner)

- **Summary** — Drafted the scoped inventory, keys, relationships, evidence and
  history rules, migration practice and classified open questions. Retained
  measured_at and labelled retry and correction choices as proposals.
- **Files** — Modified docs/DATABASE.md, this handoff and the DB-001 card only.
- **Diff** — Run `git diff` on claude/0B-project-foundation.
- **Commands and results** — Initial `git status` was clean and
  `git branch --show-current` matched the card. The Windows Python alias
  was inaccessible. With installed Python 3.13 first on the process PATH,
  queue lists showed DB-001 in_progress and no tasks needing the user.
  `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`
  printed `ok: 3 task card(s) valid`. Before reporting, `git status` and
  `git diff --stat` showed only docs/DATABASE.md (+374/-4). `git diff --check`
  passed with a line-ending warning.
- **Coverage** — Inline Python compared ordered §7.1 headings through §7.2
  against draft level-four headings, checked scope and proposal labels and
  matched diagram endpoints and optionality to FKs. First scope regex failed
  with `re.PatternError: nothing to repeat at position 0` due to stdin encoding.
  Using an escaped Unicode dash returned `21 tables checked 22 edges checked`.
  No deferrals.
- **Tests and limitations** — Documentation only. No runtime schema, isolation
  or migration tests apply. Mermaid rendering was not tested.
- **Deviations** — None.
- **Follow-up** — Claude to review proposals and route security questions
  before implementation. No access or authentication decision made.

### Revision after Claude's first review

- Replaced is_derived with value_nature, added signal_family and indexed
  the workspace breakdown by family and time. Documented discovery states,
  merge targets, source and first appearance. Kept unapproved designers
  workspace-local while retaining the §7.1 status vocabulary. Added trend
  label checks and configurable thresholds. Proposed deriving provider
  health from visible runs. No policy edits.
- Used installed Python 3.13 on the process PATH after the alias failed.
  Inline Python compared ordered §7.1 names to the revised level-four
  headings and printed `21 table headings match`.
  `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`
  printed `ok: 4 task card(s) valid`. Before this report, `git status` showed
  only the card and database draft. `git diff --stat` reported 2 files changed,
  23 insertions(+), 4 deletions(-). `git diff --check` passed with LF to CRLF
  warnings. This revision changes documentation only.

## 5. Review (written by reviewer: claude)

- **What was inspected:** the full `docs/DATABASE.md` (376 lines), read in full; the
  section 4 report; `git status` (3 authorized files); and a check of the §7.1 table
  list against the document.
- **Acceptance criteria:**
  1. PASS. All 21 §7.1 tables are present.
  2. PASS. There is a blanket **Proposed (Codex)** label plus per-table labels.
  3. PASS. The History section covers append-only storage, the retry key, a correction
     chain via `supersedes_id`, and fresh-collection snapshots.
  4. PARTIAL. See finding 1.
  5. PASS. Each table heading states Global, Workspace, or Mixed.
  6. PASS. There are 7 open questions, each classified.
  7. PASS.
- **Findings.** Blocking (product semantics). These are small additions:
  1. `observations`: add `signal_family` with C in (`search_interest`,
     `visual_discovery`, `social_discussion`, `video_attention`, `editorial_attention`,
     `marketplace_supply`, `marketplace_demand`) (§4.1.1 table). Also add
     `value_nature` with C in (`raw`, `sampled`, `estimated`, `normalized`,
     `ai_derived`) (§4.1.1, "Whether the value is raw, sampled, estimated,
     normalized, or AI-derived"). This replaces or subsumes `is_derived`. Add
     `I(workspace_id, signal_family, measured_at)` for the dashboard's signal breakdown.
  2. `keyword_discoveries`:
     - Add C status in (`pending`, `approved`, `rejected`, `needs_review`, `merged`)
       (§3.3, plus §4.1.1 "approve, reject, merge, and watch").
     - Add `merged_into_keyword_id?->keywords` and `merged_into_entity_id?->entities`,
       with C that both are absent unless status = merged.
     - Add `first_seen_at:timestamptz` and `data_source_id?->data_sources` for the
       §3.3 "discovery source", which is not the same as `created_at`.
  3. `designers` is Global but allows `status = pending`. State explicitly that
     unapproved designer candidates live **only** in the workspace-scoped
     `keyword_discoveries` (`candidate_type = designer`). A `designers` row is created
     only on approval, so one workspace's discovery never leaks to another. If you
     disagree, explain why in the handoff.
  4. `trend_scores`: add C `trend_label` in (`emerging`, `rising`, `accelerating`,
     `stable`, `cooling`, `declining`, `insufficient_data`) (§6.3), with thresholds
     held in configuration.

  Non-blocking:

  5. `data_sources` holds approval state but not the §24.5 operational states
     (healthy, delayed, rate-limited, and so on). Add one sentence saying these are
     **derived** from recent `ingestion_runs` and not stored. Or propose a
     `health_status` column; either is fine, just pick one.
  6. Claude will align `docs/DATA_POLICY.md` provider states to your
     `approval_status` values (`pending`, `approved`, `denied`, `revoked`). No action
     needed from you.
- **Decision:** changes_requested. Findings 1–4 are required; finding 5 is optional
  but welcome.

### Round 2 (Claude)

- **Inspected:** `git show 202aa38 -- docs/DATABASE.md` (the revision commit only), and
  the section 4 revision report.
- **Findings 1–4 resolved:**
  - `signal_family` and `value_nature` have checks plus the breakdown index;
  - discovery has a status check, merge targets with a scope rule, `first_seen_at`, and
    `data_source_id`;
  - unapproved designers stay in the workspace's `keyword_discoveries`;
  - `trend_label` has a check, with thresholds in configuration.
- **Finding 5:** resolved; provider health is derived from `ingestion_runs`.
- **Remaining non-blocking item (for the Phase 1 migration task):** when
  `status = merged`, require at least one merge target. At present the check only
  forbids targets on non-merged rows.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed 2026-12-13 by Claude as the delegate (D-005). `DATABASE.md` is now the
authoritative draft schema for Phase 1. Open questions 5–7 (security) are escalation
material and will be brought to the user before the related Phase 1 work.
