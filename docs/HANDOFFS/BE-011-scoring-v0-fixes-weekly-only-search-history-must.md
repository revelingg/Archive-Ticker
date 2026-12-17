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

- **Restated outcome:** Preserve supported daily momentum, recover weekly comparisons with lower confidence, and explain the chart scale for existing and future Trends data.
- **Ambiguities / conflicts found:** Please confirm that complete weeks means four consecutive weekly slots, allowing the latest partial numeric slot as requested. The provider sums present aliases within one request (backend/app/providers/trends.py), as required by the provider note. Two indices can total 168 without cross-request stitching. D-016 wants a 0–100 graph. Changing stored sums would change approved metric semantics and leave historical rows inconsistent.
- **Git state observed:** Clean on `codex/BE-011-scoring-weekly`.
- **Plan for Claude's review:**
  1. In backend/app/services/scoring.py retain daily selection first. Only on insufficient daily coverage, evaluate weekly batches separately using the same UTC fortnights, two consecutive starts per side, median levels and positive baseline. Preserve daily level and seasonal rules. Record basis and step_days in components. Count each weekly observation once toward confidence out of 28, half for partial. Keep unsupported results null and adjust the missing reason.
  2. Propose an additive nullable `display_index` on ObservationPoint in the response schema and services/metrics.py for Trends entity history only, subject to scope approval. Divide the sum by metadata components_present for the mean of available indices, leaving absent or invalid denominators null. Preserve raw value, quality, storage and scoring. Document the scale in API_CONTRACTS and SCORING with review dates. Claude would need to use this field for the chart. Confirm this approach before implementation.
  3. Add labelled fixtures for weekly-only, mixed resolution, gaps, separate batches, nonpositive baseline, partial weight, lower confidence, and historical multi-term sums, including missing components. Retain existing tests. Run backend ruff check, ruff format --check, type check, pytest including PostgreSQL, migration checks including alembic check, docs and sanitization checks. Re-score locally offline via `python -m app.worker score` and report Saint Laurent inputs, basis, change, confidence and label. If the actual history lacks four eligible slots, report the evidence without relaxing eligibility.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-17: approved, with these answers and conditions.**
  1. **Complete weeks:** yes. Four consecutive weekly slots (2 against 2), with the latest partial numeric slot allowed and counted as partial, as you describe. Daily keeps precedence. If Saint Laurent's real history doesn't qualify, report the evidence; don't relax eligibility.
  2. **`display_index`:** approved as an additive, nullable field on ObservationPoint for Trends series. Storage, the raw value and scoring stay unchanged. Document it in API_CONTRACTS §4 and SCORING.md, and say in SCORING.md why raw values can exceed 100 (alias sums within one request). The frontend will chart `display_index` when present, in a follow-up FE card.
  3. **Missing reasons:** keep them machine codes in `component_scores_json`. The UI words them (D-016), so no user-facing text in the backend.
  4. The test, migration and lint plan is accepted as written; report the re-score numbers for Saint Laurent and Dior Jeans in §4.

## 4. Completion report (written by owner)

Daily coverage takes precedence. Four consecutive weekly starts in one batch
can now supply momentum, with half weight for partial dates. Daily level and
seasonal rules remain unchanged. Component missing reasons are codes.

Local cycle ending 2026-12-15 09:24:54 UTC, verified through a read-only
workspace-scoped Python query using scores.history and scores.inputs after
`python -m app.worker score` printed `83` (scores written).

| Entity | Input | Medians | change_14d | Velocity | Confidence | Label |
|---|---|---|---|---|---|---|
| Saint Laurent | Weekly, Nov 22 and 29, Dec 6 and 13, all partial (125, 119, 116, 126) | 122 to 121 | -0.8230% | 49.7942 | 2.3810 | stable |
| Dior Jeans | Daily, 14 + 14 dates, mixed quality | 84 to 100 | +17.3913% | 54.3478 | 22.6190 | stable |

Inspect `git diff` for backend app services scoring and metrics, metrics schema,
synthetic scoring and collection fixtures, docs/SCORING.md, docs/API_CONTRACTS.md
section 4 and coordination files. No files created or deleted. The frontend
follow-up should chart display_index. Raw alias sums and storage remain intact.

Backend checks using the project virtual environment after fixing Ruff import
order and pairwise findings:

- `ruff check .` All checks passed!
- `ruff format --check .` 57 files already formatted
- `mypy app tests` Success: no issues found in 50 source files
- `alembic check` No new upgrade operations detected.
- `alembic upgrade head --sql` exit 0
- `pytest -q` 127 passed, 1 warning, 9 errors in 33.55s (PermissionError in temporary directory setup).
- `pytest -q --basetemp=.pytest_cache/be011-$([guid]::NewGuid()) --tb=short`
  136 passed, 1 warning in 33.26s including PostgreSQL. Starlette warned about
  deprecated TestClient httpx usage.
- At root, `python scripts/check_docs.py` docs lint: ok (76 files checked)
  and `python scripts/sanitize.py --all` sanitize: ok. No allow markers.

No skipped checks or scope deviations. No provider calls.

## 5. Review (written by reviewer: claude)

- **Inspected:** `git diff 2200860` over scoring.py (weekly fallback inside `analyze`, `missing_reasons` codes), metrics.py and schemas (`display_index`), both fixture test files, SCORING.md and API_CONTRACTS §4.
- **Re-run:** ruff check and format ok; mypy ok (50 files); `alembic check` clean; `pytest` 136 passed, including PostgreSQL (with a fresh basetemp).
- **Live check:** after rebuilding the api container, `GET /trends/<Saint Laurent>` returns `stable`, change_14d −0.82%, velocity 49.8, confidence 2.38 (low), with `basis: weekly`, `step_days: 7` and counts [2, 2]. Dior Jeans is unchanged at +17.39% (daily).
- **`display_index`:** present on every valued Trends point and within 0–100. The raw sums of up to 174 are preserved. Dior Jeans' 5-year weekly series (262 points) and 31 daily points are both served.
- **Acceptance criteria:**
  1. Weekly-only scores with `basis: weekly` and lower confidence: **pass** (fixture tests, and Saint Laurent live).
  2. Daily precedence; existing tests unchanged: **pass**.
  3. Scale exposed and documented (`display_index`; SCORING.md explains the sums above 100): **pass**.
  4. Saint Laurent is no longer `insufficient_data`: **pass**.
  5. Checks and docs: **pass**.
- **Non-blocking:**
  - The weekly batch choice relies on the newest-collected ordering of `batches`, which matches SCORING.md ("newest eligible").
  - The SCORING.md status line still reads "M4 implementation under review". Fix it on the next scoring touch.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)
