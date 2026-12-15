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

- **Inspected** `git show f551ad3 -- .gitignore docs/DECISIONS.md docs/ROADMAP.md docs/data-sources`
  against DATABASE v3, DATA_POLICY §§1–2 and 5 and the source template.
  `git check-ignore -v data/imports/trends_csv/example.csv` matched .gitignore line 48.
- **Acceptance criteria**
  1. Pass. NULL with insufficient satisfies the observation check. Daily aggregation
     fits the time windows. methodology_version separates exports and allows aliases
     from the same export to share a scale.
  2. Pass. D-010 distinguishes consecutive periods, same-period levels a year apart
     and changes over matched weeks. M4 can specify windows and coverage thresholds.
  3. Pass against v3. Workspace candidates can carry candidate_type and data_source_id
     and cite source records via discovery_evidence. M3 will need migrations for
     both discovery tables beyond the M1 baseline.
  4. Pass. `python scripts/check_docs.py` returned `docs lint: ok (25 files checked)`.
- **Blocking changes**
  1. Update ROADMAP.md line 3 to Last reviewed: 2026-12-15 (DOC-004).
     The changed roadmap still attributes review to FE-002.
  2. In google-trends-csv.md, cite applicable provider terms for AI transfer and
     personal research reuse or mark those permissions unknown pending verification.
     Public, non-personal terms alone do not establish reuse rights under DATA_POLICY
     §§1 and 5. Keep the provider pending.
- **Decision** changes_requested.

### Revision 1 (Claude)

1. The ROADMAP stamp now reads `Last reviewed: 2026-12-15 (DOC-004)`.
2. In the source note, commercial-use rights and AI transfer are now **unknown, pending
   verification**. No AI transfer happens until they are verified. The provider stays
   `pending`.

`check_docs.py`: ok.

### Revision 1 review (Codex)

Accepted. Both findings are resolved in `5c4fbf7`. ROADMAP carries the DOC-004
review date. The pending source note marks personal and commercial reuse and AI
transfer as unverified and bars transfer until verification is recorded.

1. NULL with insufficient satisfies the v3 check. Daily aggregation preserves
   export boundaries and aliases within one export share a scale.
2. D-010 defines the three comparisons for M4, including matched changes a year apart.
3. Related queries fit the v3 candidate, source and evidence fields.
4. `python scripts/check_docs.py` returned `docs lint: ok (25 files checked)`.
   `git check-ignore -v data/imports/trends_csv/example.csv` matched `.gitignore:48:data/`.

## 6. Closure (written by user, or recorded on the user's behalf)
