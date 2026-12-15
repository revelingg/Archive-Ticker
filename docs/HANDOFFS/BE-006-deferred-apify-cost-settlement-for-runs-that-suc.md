# BE-006: Deferred Apify cost settlement for runs that succeeded at their ceiling

Task card: [docs/AGENT_QUEUE/BE-006.md](../AGENT_QUEUE/BE-006.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** the budget guard must reflect real spend.
  - In the BE-005 live runs, all three social runs settled at their ceilings because
    billing still lagged at the post-fetch re-read.

    | Run | Recorded ceiling | Actual Apify charge |
    |---|---|---|
    | `ig_posts` | $0.063 | $0.052 |
    | `ig_details` | $0.0191 | $0.0027 |
    | `tiktok` | $0.50 | $0.075 |

  - A TikTok run therefore holds $0.50 of a $1 budget for the rest of the month.
- **Background:** BE-004 (settlement rule) and BE-005 (`reconcile`, and
  `provider_run_id` in `request_json`).
- **Scope:**
  1. Extend `python -m app.worker reconcile`, or add a `settle` step that it also
     runs. For each Apify run whose `request_json.reserved` is still true and that has
     a `provider_run_id` (succeeded or failed):
     - re-read the provider run, outside any DB transaction;
     - apply the BE-004 rule (`_settled_cost`), using the stored `records_seen` or
       the dataset count;
     - when the rule settles, write the cost and set `reserved=false` under the lock.
     The command is idempotent and never re-ingests or dispatches.
  2. The scheduler runs this settlement step before each scheduled collection batch.
  3. A run that still can't be settled keeps its ceiling. After 24 hours, record a
     warning in `warnings_json` (`settlement_pending`).
- **Exclusions:**
  - No schema change.
  - No new sources.
  - No live calls (Codex has no network).
- **Acceptance criteria:**
  1. Fixture: a succeeded run at a $0.50 ceiling, with a provider re-read of 20
     results plus 1 start, settles to 0.075 and clears `reserved`. A second invocation
     changes nothing.
  2. Billing that still lags keeps the ceiling. After 24 hours it adds the warning,
     once.
  3. A failed re-read, or a run without an ID, changes nothing.
  4. The budget guard admits a new run after settlement frees the reservation.
  5. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok. README and ARCHITECTURE describe the step.
- **Verification by Claude:** run PostgreSQL. Then run `reconcile` live against the
  three BE-005 runs, expecting about 0.052, 0.0027 and 0.075.
- **Branch:** `codex/BE-005-m3b-social`. Do not commit.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Release excess Apify reservations once metadata confirms billing, without dispatch or ingestion.
- **Ambiguities / conflicts found:** Use dataset itemCount because records_seen counts normalized observations. Measure 24 hours from completion. Preserve stale running job recovery.
- **Git state observed:** Clean on `codex/BE-005-m3b-social`.
- **Plan:** Reuse provider inspection outside transactions, conditionally update terminal rows under the budget lock, and call settlement from reconcile and both scheduled batches. Test lag, retries, read errors, admission and scheduling with fixtures. Update README and architecture and run offline gates.

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Manual reconciliation and both scheduled batches retry completed reservations. Reads use dataset item counts outside transactions. Locked updates preserve status, reject concurrent settlement and append one warning for billing lag after 24 hours.
- **Files modified:** backend/app/providers/apify.py, backend/app/repositories/collection.py, backend/app/services/collection.py, backend/app/worker.py, backend/tests/test_collection__fixture.py, README.md, docs/ARCHITECTURE.md, this handoff and the card. No additions or deletions.
- **Diff:** `git diff`.
- **Commands and results:** From backend with the existing virtual environment on PATH and PYTHONUTF8=1:
  - `ruff check .` → All checks passed!
  - `ruff format --check .` → 41 files already formatted
  - `mypy app tests` → Success: no issues found in 36 source files
  - `pytest -m "not postgres" -q --tb=short` → 59 passed, 57 deselected, 1 warning, 4 errors in 3.44s. PermissionError: [WinError 5] Access is denied (default temporary directory, personal path omitted).
  - `pytest -m "not postgres" --basetemp=".pytest_cache/be006-$([guid]::NewGuid())" | Select-Object -Last 13` → 63 passed, 57 deselected, 1 warning in 3.10s. Starlette TestClient httpx deprecation.
  - `alembic upgrade head --sql > $null` → exit 0.
- **Tests and follow-up:** Offline SQLite and synthetic HTTP fixtures verify $0.50 to $0.075, admission, retries, warning timing, failed reads, missing IDs, concurrent settlement and scheduling. No network permitted. Claude to verify PostgreSQL and the three live runs.
- **Deviations:** None. Plan approval optional.
- **Docs updated:** README and ARCHITECTURE. `python scripts/check_docs.py` → docs lint: ok (29 files checked).
- **Sanitization:** `python scripts/sanitize.py --all` → sanitize: ok. No markers added.

## 5. Review (written by reviewer: claude)

**Claude, 2026-12-15.**

- **Inspected:**
  - `settle` re-reads billing outside transactions, never dispatches or ingests,
    and runs before stale-run recovery.
  - `inspect_run` makes no network call while `APIFY_LIVE` is false. That is correct.
- **Re-run:** ruff and mypy clean; **full pytest, including PostgreSQL: 120 passed.**
- **Live check:**
  - `reconcile` with live off settled 0 and made no network call.
  - With `APIFY_LIVE=true` it settled 3. The BE-005 runs went from 0.0630 to 0.052,
    0.0191 to 0.0027, and 0.50 to 0.075, matching Apify's final charges, and
    `reserved` became false.
  - A second invocation settled 0, so it is idempotent.
- **Acceptance criteria 1–5:** pass.
- **Nit, non-blocking:** costs keep float noise (`0.07500000000000001`). Quantize to 6
  decimal places on the next touch.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
