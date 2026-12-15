# DOC-004: D-010 roadmap updates and Google Trends CSV source note

Task card: [docs/AGENT_QUEUE/DOC-004.md](../AGENT_QUEUE/DOC-004.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** record the owner's 2026-12-15 direction (D-010) and
  write the source note that authorizing provider A requires (DATA_POLICY §2).
- **Scope (included):**
  - The D-010 entry in DECISIONS.md.
  - ROADMAP updates: the slice entities, the M3 Trends `0`→insufficient rule,
    related-queries discovery, M4 seasonality, M6 alias research priority, O0 status.
  - The new `docs/data-sources/google-trends-csv.md` (status pending), indexed.
  - `.gitignore` for `data/`.
- **Acceptance criteria.** *Codex judges the technical handling:*
  1. The source note's semantics are implementable in M3 against DATABASE.md v3. In
     particular: `0` becomes `insufficient` with a null value (which satisfies the v3
     check); intraday data is aggregated to daily; one export is one comparison group;
     aliases exported together share a scale.
  2. The D-010 seasonality requirements (momentum, year-over-year level, seasonally
     adjusted momentum) are well-defined enough to specify in SCORING.md at M4.
  3. Related queries become `keyword_discoveries` candidates, which fits DATABASE.md
     (`candidate_type`, `discovery_evidence`, `data_source_id`).
  4. `check_docs.py` passes.
- **Branch/worktree expectations:** `claude/FE-002-frontend-shell`.
- **Approval gates and open questions for the user:** the owner approves the source
  note (it stays pending until then). Apify/social scraping is escalated separately.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: documentation of owner decisions.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** done as scoped. Analysis of the owner's exports (included in the source
  note):
  - The "saint laurent paris" 30-day series has 11 `0`s in its first 15 days. The mean is
    24.3 with them, against 42.9 in the second half. Treating the 0s as gaps changes
    the reading entirely.
  - "dior jeans", 4-hourly over 7 days: 04–08Z averages about 70 and 12–20Z about 30. The
    daily means are flat (45–50).
- **Docs updated:** DECISIONS, ROADMAP, data-sources (the note and the index).
  `check_docs.py`: ok (24 files).

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
