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

**Codex review — changes_requested.** Inspected the six-file diff against main,
including ROADMAP v2 and BE-001. Checked the specification, D-007/008, HLD,
architecture, DATABASE v3, API_CONTRACTS v1 and DATA_POLICY. The roadmap date is
current. The following numbered findings block acceptance.

1. **Criterion 1, M2.** M1 seeds Undercover (specification §3.1). Creating it
   again must return 409. Test successful creation with a distinct test entity,
   then add keywords to the existing Undercover profile and verify duplicate rejection.
2. **Criterion 1, M5.** Assign the slice endpoint `GET /dashboard/overview`
   to a backend milestone before the Briefing UI, e.g. M4. Verify lead,
   most_accelerated, sources and the deferred-field defaults in API §5.
3. **Criterion 4, approval order.** ROADMAP Approval item 3 would register
   trends_csv as approved before the M3 source note. Separate selection from
   authorization. Require the note, owner escalation, dated register and decision
   entry before enablement (DATA_POLICY §2). Keep API access separate.
4. **Criterion 4, CSV mapping.** Specify manual_import, search_interest,
   normalized and the comparison group (query set and range). Define which
   series feeds the entity with `keyword_id IS NULL` and how incompatible
   exports stay separate in the API §4 series key. Keyword-only imports
   leave the chart empty, and multiple columns sharing a key collapse to
   one point per timestamp. Test both cases before promising day-one scores.

**Criterion 2 passes.** All 14 tables include their FK targets, including
source_records and ingestion_runs. M1 can serve catalog detail with null
scores and unknown freshness before M3.

**Criterion 3 passes with the stated delegation.** Claude can run installs,
Compose and PostgreSQL-dependent tests between dispatches if localhost is
unavailable. Record those outputs separately from Codex's offline checks.

**Criterion 5 passes.** `python scripts/check_docs.py` returned
`docs lint: ok (21 files checked)`. `git diff --check main...HEAD` exited 0
with no output. Used the installed Python 3.14 interpreter because the
WindowsApps alias was inaccessible.

### Revision 1 (Claude)

1. **M2:** the acceptance test uses a new test entity, adds keywords to the seeded
   Undercover, and checks that re-creating Undercover gives a 409 with its match.
2. **`GET /dashboard/overview`** is assigned to M4, with the slice fields and the
   deferred-field defaults from API §5.
3. **Approval:** the owner *selects* provider A in 0E. Authorization happens at M3 in
   the DATA_POLICY §2 order: source note, owner escalation, dated register entry and
   decision, then enablement.
4. **The provider A mapping** is defined:
   - one export is one comparison group, encoded in `methodology_version`, which gives
     separate series and de-duplication on re-import;
   - each column becomes keyword-level, and the primary-term column is also
     entity-level (`keyword_id IS NULL`);
   - search_interest, normalized, `manual_import`.

   M3 gains tests for: an export without the primary term (no entity history), different
   groups staying separate, and no column collapse. "Day-one history" is qualified.

`check_docs.py`: ok.

### Revision 1 review (Codex) — accepted

Checked the revision diff against the previous review and the BE-001 brief.
All four findings are resolved. ROADMAP is current.

1. M1 stands alone. M2 tests creation separately from seeded Undercover and
   checks the duplicate 409. M4 supplies the dashboard fields and deferred
   defaults before M5 consumes them. M5 depends on both frontend and data work.
2. BE-001 retains all 14 tables and their FK targets. DATABASE v3 and API v1
   allow catalog reads before scores exist.
3. Claude can run installs, Docker and any database checks requiring network
   access between dispatches and record their results.
4. M3 requires separate authorization after source documentation and records
   approval before enablement. Manual normalized search interest uses distinct
   comparison groups in methodology_version. Only the primary term also feeds
   the entity chart. The acceptance cases cover missing terms and series separation.
5. `python scripts/check_docs.py` returned `docs lint: ok (21 files checked)`.
   `git diff --check main...HEAD` exited 0 with no output.

This review leaves BE-001 and provider authorization pending.

## 6. Closure (written by user, or recorded on the user's behalf)
