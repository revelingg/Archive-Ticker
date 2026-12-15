# DB-003: Schema additions for API v1: discovery evidence links, origin, review notes, keyword variants, cadence, quality_status

Task card: [docs/AGENT_QUEUE/DB-003.md](../AGENT_QUEUE/DB-003.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** Codex's API-001 validation found that the API v1
  contract needs schema support it doesn't have yet. API_CONTRACTS.md marks these
  fields *(DB-003)*. Add them to `docs/DATABASE.md` so the contract is fully servable.
- **Background and relevant decisions:**
  - API-001 handoff §5 (Codex's recommendations Q2 and Q3, and blocking item 4).
  - API_CONTRACTS.md §1, §4, and §5.
- **Scope (included).** Update `docs/DATABASE.md` (design only):
  1. **`discovery_evidence`:** a link table (`discovery_id`, `source_record_id`), scoped
     to the discovery's workspace. Only permitted records are visible. It keeps
     `evidence_count` consistent with the links, or documents how the two relate.
  2. **`entities.origin`:** C in `seed`, `manual`, `discovery`. Seeds are labelled
     `seed`.
  3. **`keyword_discoveries.review_note?`:** holds the reject reason and the
     needs_review note.
  4. **Keyword variants:** the storage for merging a candidate into a keyword. Use either
     a `keyword_aliases` table or the existing structure; propose one.
  5. **`data_sources.expected_cadence_hours?`:** a typed column, for freshness (API §4).
  6. **`observations.quality_status`:** C in `measured`, `partial`, `stale`, `unknown`,
     `unavailable`, `insufficient`. `metric_value` IS NULL exactly when the status is
     `unknown`, `unavailable`, or `insufficient` (API §4 ObservationPoint).
  7. Update the ER diagram and the Status line (`DB-003`), and mark new items
     **Proposed (Codex)** where inferred.
- **Explicit exclusions:** No code. No other docs. Claude removes the *(DB-003)* markers
  in API_CONTRACTS.md after acceptance.
- **Dependencies and prerequisites:** API-001 (revision in progress; this is its schema
  half).
- **Relevant repository paths and documents:** `docs/DATABASE.md`,
  `docs/API_CONTRACTS.md`, and the API-001 handoff.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** Markdown.
- **Database implications and migrations:** Design only. Phase 1 implements it.
- **Data/provider permissions (if relevant):** Discovery evidence must respect each
  record's visibility and the provider's display permissions.
- **Error, missing-data, and failure behavior:** item 6.
- **Security, privacy, compliance requirements:** Scope the link rows to the workspace.
- **Acceptance criteria (each one verifiable):**
  1. Items 1–6 are present, with types, nullability, keys, and checks.
  2. The workspace scoping of `discovery_evidence` and keyword variants is stated.
  3. The quality_status/value rule is consistent with the History and Gaps sections.
  4. `python scripts/check_docs.py` passes. Only `docs/DATABASE.md`, this handoff, and
     the DB-003 card change.
- **Required tests and exact expected verification:** the lint and `validate` outputs go
  in section 4.
- **Commands the owner is expected to run:** `git status`, `git diff --stat`, the lint,
  and `validate`.
- **Branch/worktree expectations:** `claude/0D-api-contracts`. Do not commit.
- **Approval gates and open questions for the user:** None.
## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Document storage for all six API v1 requirements and update the ER diagram.
- **Ambiguities / conflicts found:** Propose keyword aliases and distinguish stored links from visible evidence counts to avoid leaking restricted records.
- **Git state observed (branch, `git status` summary):** Clean on `claude/0D-api-contracts`.
- **Plan (files, steps, tests, risks):** Update DATABASE.md only outside queue records. Check scope, nullability and history against API v1, inspect the diff, lint docs and validate the queue.

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Added scoped evidence links and keyword aliases, entity origin,
  review notes, provider cadence and the observation quality/value constraint.
  Stored totals count distinct links. API totals and ordering reflect visible links only.
- **Files modified:** docs/DATABASE.md, DB-003 card and this handoff. None created or deleted.
- **Diff:** `git diff -- docs/DATABASE.md`.
- **Commands actually run and their results:** `git status` initially clean,
  `git branch --show-current` returned `claude/0D-api-contracts`.
  `git diff --stat` showed only the three expected files. `git diff --check`
  passed with Git line-ending warnings. The default Python alias was inaccessible.
  With `$q=".agents/skills/agent-coordination/scripts/agent_queue.py"`:
  - `& "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe" $q validate` → `ok: 9 task card(s) valid`
  - `& "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe" scripts/check_docs.py` → `docs lint: ok (21 files checked)`
- **Tests not run and why:** No backend or migration tests for this design-only task.
- **Mocked / incomplete / unverified behavior:** No mocks. Runtime enforcement awaits Phase 1.
- **Deviations:** None.
- **Follow-up work:** Claude to reconcile API-001 provisional markers after acceptance.
- **Docs updated:** DATABASE.md inventory, ER diagram, Gaps, History, open questions and status. Lint passed above.

## 5. Review (written by reviewer: claude)

- **Inspected:** the DB-003 implementation commit's diff to `docs/DATABASE.md`, in full.
- **Criteria:**
  1. PASS. All six additions are present, with types and checks: `discovery_evidence`,
     `origin`, `review_note`, `keyword_aliases`, `expected_cadence_hours`, and the
     quality_status check plus the NULL equivalence.
  2. PASS. The scoping is explicit: links inherit the discovery's workspace, and
     aliases inherit the keyword's workspace.
  3. PASS. The quality rule is applied to every revision, consistent with the Gaps
     section.
  4. PASS. The lint passes; only the allowed files changed.
- **Docs current?** Yes. Claude removes the *(DB-003)* markers in API-001 revision 2.
- **Findings:** none blocking. A good addition: counts and sorts apply visibility first,
  so hidden links never leak through totals.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)
