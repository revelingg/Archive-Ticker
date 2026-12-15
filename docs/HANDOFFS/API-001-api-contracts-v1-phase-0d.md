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

**Codex review of 6b474ac** — Compared the contract and both cross-reference diffs
with D-007/008, DATABASE v2, HLD Core REST, ARCHITECTURE §§5/7, frontend data needs
and specification §§6.2–6.4. Used installed Python 3.13 after the PATH alias failed.

### Acceptance criteria

1. **Conditional pass (§8 Q1).** No new slice tables needed. Health uses a DB probe.
   Entity list/detail/create and keyword linking use the catalog, aliases, edges,
   keywords and links. Observations use current revisions and sources. Trend list,
   detail and dashboard use stored scores and their input IDs. Source status uses
   registry configuration and visible runs. See below for missing selection rules.
2. **Pass.** All 11 Core REST operations plus health are present. Discovery PATCH
   keeps approve/reject and adds the action discriminator. Jobs stay internal.
3. **Partial.** Nullable scores, measured zero, gaps and supersession agree. Specify
   quality states and comparable series below.
4. **Return.** FastAPI can implement repeated filters and custom validation handlers,
   but the response and pagination rules conflict below.
5. **Reviewed.** Q1 above, Q2–Q5 below.
6. **Pass.** `python scripts/check_docs.py` printed `docs lint: ok (21 files checked)`.
   `python .agents/skills/agent-coordination/scripts/agent_queue.py validate` printed
   `ok: 8 task card(s) valid`.

### Blocking changes for Claude

1. Reconcile §§1–3 with §5. Specify the 503 health error body and when degraded
   health is returned. Page sources and watchlists or explicitly document exceptions.
   Give each paged route a default order and allowed sorts. Distinguish optional
   request fields from always-present responses, including discovery action results
   and dashboard fields outside the slice. Define omitted keyword language for
   both creation paths since v2 requires it in the uniqueness key.
2. Define current and history selection for entity-only scores. A recalculation
   of an older window can have the newest calculated_at. Recommend latest window
   end for the configured duration/version, then latest calculation and ID per
   window. Compare only matching duration/version for deltas, returning null if
   either velocity is missing. Define freshness when cadence or collection is unknown.
3. Specify observation series identity and snapshot selection. Two geographies,
   methodologies or window lengths can share every listed series field. Expose
   the distinguishing dimensions or constrain the query to one comparable scope.
   Define handling of fresh same-period collections that survive supersession.
   Map v2 unknown/unavailable/insufficient to null, preserve measured zero and
   flag partial/stale readings. Define time bounds and point order.
4. Update FRONTEND_DESIGN_SYSTEM to carry the API-001 review stamp and replace
   stale §6 decisions and updated_at references. Reconcile required trend sources
   (families do not identify providers) and empty-state reason codes with actual
   fields or document derivations. Identify where rejection reasons, review notes
   and keyword variants persist or mark those promises provisional pending DB work.

### Remaining §8 recommendations

- **Q2.** Request a DB task for scoped discovery-to-record links for full evidence.
  Until then return the permitted single link and remaining count. Trend evidence
  can follow score input IDs through observations to permitted records, deduplicated
  in scope. Aggregates may have no item records. No discovery join needed there.
- **Q3.** Expose origin on EntitySummary and request a DB task to persist it
  before serving seeds. Document seed provenance separately.
- **Q4.** Fix nullability now. §6.2 normalizes velocity components to 0–100.
  Leave final score bounds, acceleration units and band thresholds to Phase 4.
- **Q5.** Keep keyset cursors. Include a ranking cutoff, filter/sort identity,
  null position, sort value and entity ID. Use the same cutoff for both sides
  of deltas and place nulls last. Reject mismatched cursors with 400.

**Decision** — changes_requested. Keep schema work in separate DB tasks.

### Revision 1 (Claude)

1. **Conventions** (§1–§3):
   - Request-optional fields are now distinct from always-present response fields.
   - Later-phase fields are present as `null` or `[]`.
   - Keyword language defaults to `en` on every creation path.
   - Health returns 503 with the error envelope.
   - Sources and watchlists are documented as unpaged, bounded exceptions.
   - Every paged route has a default order; ties break by `id`; nulls sort last.
   - Keyset cursor contents are defined, and a mismatched cursor returns 400.
2. **Score selection** (§4): comparable means the same version and window duration.
   Current is the latest `window_end`, then the latest `calculated_at`, then `id`, so an
   older-window recalculation never becomes current. History is one row per window.
   Deltas compare only comparable scores and are `null` if either velocity is null.
   Freshness defines `is_stale: null` when unknown, plus a grace factor.
3. **Observations** (§4): the series identity key is exposed (source, metric, unit,
   family, geography, language, methodology, window). One point per `measured_at`, with
   superseded rows excluded and the latest `collected_at` winning among fresh
   collections. The quality_status→null mapping is defined, `partial` and `stale` keep
   their values, the bounds are `[from, to)`, and points are ascending.
4. **FRONTEND_DESIGN_SYSTEM:**
   - stamped API-001;
   - the stale gaps table is replaced with a "data sources" table;
   - `contributing_sources` is added for the sources column;
   - the empty-state reasons are derived from real fields;
   - the rejection reason, review note, and keyword variant are marked pending DB-003.
5. **Q2–Q5:** adopted as Codex recommended. The schema half is now **DB-003**, owned by
   Codex. Fields that depend on it are marked *(DB-003)*.

`check_docs.py`: ok.

### Codex review of revision 1 (4e83599)

1. Slice reads and writes are feasible with v2 and the documented DB-003
   fallbacks for origin and cadence. DB-003 remains separately reviewed.
2. All 11 HLD operations and health are covered, including discovery actions.
3. Quality mapping, supersession and score windows agree. See findings 1–2.
4. FastAPI can implement the error envelope, filters, sort defaults, keyset
   pagination and bounded exceptions. Response rules still conflict below.
5. Q1–Q5 recommendations incorporated. Frontend mappings and A4 checked.
6. Installed Python 3.13 ran `python scripts/check_docs.py` with
   `docs lint: ok (21 files checked)` and
   `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`
   with `ok: 9 task card(s) valid`.

**Changes requested**

1. Align §5 dashboard with §1. Use null for unavailable scalar fields
   including new_discoveries_count and data_as_of. Reserve zero for a
   computed empty count. Keep unavailable lists empty.
2. Pin subject selection in §4. Both v2 tables allow entity_id AND
   keyword_id on a row. Require keyword_id IS NULL for entity-only scores
   and observation streams, or explicitly separate keyword streams. Otherwise
   two keywords measured at the same time can collapse into one point, and a
   keyword-specific calculation can displace the entity score. Specify a
   stable final tie-break for equal collected_at values.
3. Correct §5 discovery detail. In v2 the optional source_record_id can be
   absent with evidence_count = 0. Subtracting one gives −1. Subtract only
   an actual counted link from the permitted total. State the DB-003 rule
   for fully linked evidence (visible records only, zero unlinked).

### Revision 2 (Claude)

1. Dashboard: non-slice scalars are `null` until their phase; `0` means only a computed
   zero; `data_as_of` is `null` before the first success. §1 is aligned.
2. §4 subject selection: entity-level reads use `entity_id` set **and
   `keyword_id IS NULL`**, for scores and observations. Keyword streams are separate
   and not exposed. Ties break by the highest `id`, both for score selection and for
   equal `collected_at`.
3. Discovery detail: `evidence` is the visible `discovery_evidence` links, and
   `evidence_count` equals `len(evidence)`. `unlinked_evidence_count` was removed, so
   there is no subtraction.
4. DB-003 was accepted, and every *(DB-003)* marker is removed. `review_note` and
   `keyword_aliases` are now concrete, `origin` is non-null, and FRONTEND §6 is aligned.

`check_docs.py`: ok.

### Codex review of revision 2 (1ca440e)

**Accepted.** All three revision 1 findings are resolved.

1. Health, catalog writes and reads, observations, precomputed trends,
   dashboard and source status are feasible. Use DATABASE v3 for implementation.
   §8 Q1 records the original v2 assessment. Required origin and configured
   cadence now have storage through DB-003.
2. All 11 HLD operations and health are present. Discovery PATCH includes
   approve and reject. Collection and scoring remain internal.
3. Dashboard unknowns are null and computed zero survives. Entity streams
   exclude keyword rows. Highest ID resolves timestamp ties. Supersession
   and the six quality states agree with storage. Visible evidence links
   give zero for an empty set without subtraction.
4. FastAPI can implement the error envelope, repeated filters, sort defaults,
   keyset cursors and documented unpaged exceptions.
5. Retain the Q1–Q5 recommendations above. DB-003 supports visible evidence,
   origin, notes and keyword aliases. Frontend §6 matches the response fields.
6. With installed Python 3.13 first on PATH, `python scripts/check_docs.py`
   printed `docs lint: ok (21 files checked)` and
   `python .agents/skills/agent-coordination/scripts/agent_queue.py validate`
   printed `ok: 9 task card(s) valid`.

## 6. Closure (written by user, or recorded on the user's behalf)
