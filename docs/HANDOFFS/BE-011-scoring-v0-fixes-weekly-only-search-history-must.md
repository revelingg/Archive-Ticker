# BE-011: Scoring v0 fixes: weekly-only search history must score; keep Trends values on the 0-100 scale

Task card: [docs/AGENT_QUEUE/BE-011.md](../AGENT_QUEUE/BE-011.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome:** a seed with real Google Trends history gets a real score. Today Saint Laurent has about 350 Trends observations from September 2025 to December 2026, yet `GET /trends/{id}` returns `insufficient_data` ("search: insufficient daily coverage or nonpositive baseline"). Its latest refresh returned only `insufficient` and `partial` rows, so there's no daily coverage in the last 28 days. The owner reads this as "no data" (D-016 walkthrough). Before funding Apify credits, the owner wants the logic to be shown accurate.
- **Problems:**
  1. **Weekly-only scoring.** When daily coverage for the 14+14-day window is missing but weekly points exist, scoring should fall back to a comparable weekly comparison: the latest 2 complete weeks against the 2 before. Record the step in `component_scores_json` (for example `"step_days": 7` and `"basis": "weekly"`) and lower the confidence accordingly. Do not invent daily values.
  2. **Values above 100.** Trends observations exceed 100 (Saint Laurent up to 168, Dior Jeans up to 137). Google Trends indices are 0–100 within one request. Find where values are stitched or rescaled across requests. Either keep the stored values on the request's own 0–100 scale (with the rescale factor in metadata), or document the stitched scale in SCORING.md and expose it, so the UI can label the axis honestly. Prefer the first.
  3. **Partial points.** The latest partial week counts in the comparison as partial; that is current behaviour, so confirm it and keep it.
- **Scope:** `backend/app/services/scoring*`, the Trends normalization, tests and SCORING.md. No API shape changes unless the scale needs a field; if one is needed, propose it in §2 first.
- **Acceptance:**
  1. A fixture with weekly-only history in the last 28 days scores with a non-null `change_14d`, `basis: weekly`, and confidence below the equivalent daily case.
  2. Daily data still takes precedence; existing scoring tests pass unchanged.
  3. Stored or served Trends values stay within 0–100, or the stitched scale is documented and exposed; tests cover the chosen behaviour.
  4. A re-score of the local data gives Saint Laurent a score that isn't `insufficient_data` (reported in §4 with the numbers).
  5. `pytest` passes, including the PostgreSQL tests, and `alembic check` is clean; SCORING.md is updated.
- **Context:** D-013, D-014, D-016; docs/SCORING.md; API_CONTRACTS §4.
- **Approval gates:** none, beyond the §2 plan review by Claude.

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
- **Docs updated (or 'none needed: <reason>'), and `scripts/check_docs.py` result:**
- **`scripts/sanitize.py --all` result, and any `sanitize: allow` markers added (with reasons):**

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
