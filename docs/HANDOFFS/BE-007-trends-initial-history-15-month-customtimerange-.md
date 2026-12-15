# BE-007: Trends initial history: 15-month customTimeRange instead of today 5-y (D-013)

Task card: [docs/AGENT_QUEUE/BE-007.md](../AGENT_QUEUE/BE-007.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** D-013 (owner, 2026-12-15) favours short-term
  windows and replaces the five-year backfill. Initial history becomes one Trends pull
  over the last 15 months, enough for the 13-month seasonal minimum.
- **Scope:**
  - In `providers/trends.py`, a backfill sends
    `customTimeRange="<today-15 months> <today>"` (`YYYY-MM-DD YYYY-MM-DD`, UTC)
    instead of `timeRange=today 5-y`. Refresh stays `today 3-m`.
  - Normalization handles the weekly resolution this returns.
  - The fixture input-snapshot test is updated.
  - Update the Trends source note and the ROADMAP "Planned in BE-007" text to
    describe the current behaviour.
- **Exclusions:** no schema change, and no re-running of existing backfills.
- **Acceptance criteria:**
  1. An input-snapshot test proves backfill sends a 15-month `customTimeRange` and no
     `timeRange`.
  2. Refresh is unchanged.
  3. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok.
- **Branch:** `codex/BE-005-m3b-social`. Do not commit.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Send one UTC 15-month Trends backfill per entity and preserve the three-month refresh.
- **Ambiguities / conflicts found:** Clamp an unavailable day to the target month's last day. No blockers.
- **Git state observed:** Clean on `codex/BE-005-m3b-social`.
- **Plan:** Change Trends input construction, test both payloads and existing seven-day normalization with synthetic fixtures, update the source note and roadmap, then run offline checks. No live pulls or schema changes.

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Backfill sends only a 15-calendar-month UTC custom range for the window. Refresh keeps `today 3-m`. Exact payload snapshots cover both paths and the May 31 to February 29 clamp. Existing normalization produced seven-day term and aggregate points.
- **Files modified:** `backend/app/providers/trends.py`, `backend/tests/test_collection__fixture.py`, both docs below, BE-007 card and handoff. No creations or deletions.
- **Diff:** `git diff`. `git diff --check` passed with a card LF/CRLF warning.
- **Commands from backend with the existing virtual environment:**
  - `ruff format app/providers/trends.py tests/test_collection__fixture.py` → 2 files reformatted
  - `ruff check` → All checks passed!
  - `ruff format --check` → 41 files already formatted
  - `mypy app tests` → Success: no issues found in 36 source files
  - `pytest -m "not postgres" -q --basetemp=.pytest_cache/be007 --tb=short` → 65 passed, 57 deselected, 1 warning in 3.18s (Starlette TestClient httpx deprecation).
- **Tests not run:** PostgreSQL and database migration checks excluded from offline scope. No schema changes.
- **Mocked:** Synthetic Actor response only. No network calls or existing backfills rerun.
- **Deviations and follow-up:** None. Plan approval exempt.
- **Docs updated:** `docs/ROADMAP.md` and `docs/data-sources/apify-google-trends.md`. `python scripts/check_docs.py` → docs lint: ok (29 files checked)
- **Sanitization:** `python scripts/sanitize.py --all` → sanitize: ok. No markers added.

## 5. Review (written by reviewer: claude)

**Claude, 2026-12-15.**

- **Inspected:** `_history_range()` gives UTC today minus 15 calendar months,
  clamped to the month's end. A backfill sends only `customTimeRange`, and a refresh
  still sends `today 3-m`.
- **Re-run:** ruff and mypy clean; **full pytest, including PostgreSQL: 122 passed.**
- **Acceptance criteria 1–3:** pass.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
