# BE-008: Biweekly collection cycle (D-014): SOCIAL_SCHEDULE biweekly default, Trends refresh today 1-m

Task card: [docs/AGENT_QUEUE/BE-008.md](../AGENT_QUEUE/BE-008.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** D-014 (owner, 2026-12-15): "every 2 weeks the
  scrapers go out and rescrape". Trends are judged on sub-30-day windows.
- **Scope:**
  1. **`SOCIAL_SCHEDULE`** accepts `biweekly`, `weekly` or `daily`, and defaults to
     **`biweekly`**.
     - Biweekly means one cycle every 14 days. Anchor it to a fixed UTC epoch Monday,
       so restarts don't shift it.
     - The cycle runs, in order:
       - `reconcile` (settlement);
       - Trends refresh for monitored entities;
       - the social collections.
  2. **The Trends refresh uses `timeRange=today 1-m`** (daily resolution). Backfill
     stays the BE-007 15-month `customTimeRange`.
  3. **Docs and config:**
     - Update `.env.example`, `docker-compose.yml`, README, ARCHITECTURE, the ROADMAP
       M3b cadence text and the cost estimate (a biweekly cycle at about $0.26 a cycle
       is about $0.60 a month for social), and the Trends source note.
- **Exclusions:**
  - No scoring. The 14-vs-14 windows are M4.
  - The scheduler stays off unless `WORKER_SCHEDULE_ENABLED=true`.
- **Acceptance criteria:**
  1. Scheduler tests prove the 14-day anchor, the order of steps, and that weekly and
     daily still work.
  2. A refresh input-snapshot test shows `today 1-m`.
  3. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok.
- **Branch:** `codex/BE-005-m3b-social`. Do not commit.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Run reconciliation, monitored Trends refresh and social
  collection together every 14 days by default. Preserve opt-in scheduling,
  daily redaction, cadence overrides and 15-month backfill.
- **Ambiguities / conflicts found:** No blockers. Keep the existing 04:00 UTC
  social slot and use Monday 1970-01-05 as the fixed epoch.
- **Git state observed:** Clean on `codex/BE-005-m3b-social`.
- **Plan:** Use a UTC interval job in the worker, align source freshness and seed
  defaults, change the refresh input and update config and affected docs. Test
  trigger dates across restarts, cycle order, overrides and input snapshots.
  Run backend offline checks, docs validation and sanitization.

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** One opt-in UTC interval job reconciles, refreshes all monitored
  Trends targets with `today 1-m`, then collects social snapshots. Default
  interval is 14 days from Monday 1970-01-05 04:00 UTC. Weekly and daily
  overrides also set freshness for all scheduled sources. Daily redaction
  and initial 15-month backfill remain unchanged.
- **Files modified:** `backend/app/worker.py`, providers apify and trends,
  repositories collection and seed, `backend/tests/test_collection__fixture.py`,
  `.env.example`, `docker-compose.yml`, docs below, card and handoff.
  No tracked files created or deleted.
- **Diff:** `git diff`.
- **Commands and results** using the backend virtual environment from backend
  (the system Python alias was inaccessible)
  - `ruff check .` initially flagged F401 for settle. Removed the unused import.
    Rerun gave `All checks passed!`
  - `ruff format app/repositories/collection.py tests/test_collection__fixture.py`
    gave `2 files reformatted`. `ruff format --check .` gave `41 files already formatted`.
  - `mypy app tests` gave `Success: no issues found in 36 source files`.
  - `pytest -m "not postgres" -q` initially gave 1 failed, 62 passed,
    59 deselected, 1 warning, 4 errors. The freshness assertion got
    `AssertionError: assert 'healthy' == 'delayed'` at three days. Now checks
    days 20 and 22 around the 21-day threshold. Four temp-directory permission
    errors resolved with a unique workspace base directory.
  - `pytest -m "not postgres" -q --basetemp=".pytest_cache/be008-$([guid]::NewGuid())"`
    gave `67 passed, 59 deselected, 1 warning in 3.31s` (Starlette httpx deprecation).
  - `alembic upgrade head --sql > $null` exited 0. `git diff --check` exited 0.
- **Tests not run / unverified:** Offline scope excludes PostgreSQL tests,
  online Alembic comparison and live providers. Tests use real trigger
  calculations with scheduler startup and provider calls mocked.
- **Deviations / follow-up:** None. Ready for independent review.
- **Docs updated:** README, ARCHITECTURE, ROADMAP and Apify Google Trends,
  Instagram and TikTok notes. At root `python scripts/check_docs.py` gave
  `docs lint: ok (29 files checked)`.
- **Sanitization:** `python scripts/sanitize.py --all` gave `sanitize: ok`.
  No allow markers added.

## 5. Review (written by reviewer: claude)

**Claude, 2026-12-15.**

- **Inspected:**
  - `SOCIAL_SCHEDULE` is `biweekly`, `weekly` or `daily`, and defaults to `biweekly`.
  - One `collection_cycle` runs reconcile, then the Trends refresh, then social
    collection, on an interval anchored to 1970-01-05 04:00 UTC (a Monday).
  - Expected cadence is 336 hours. The Trends refresh is `today 1-m`.
- **Re-run:**
  - ruff and mypy: clean. **Full pytest, including PostgreSQL: 126 passed.**
  - Compose: the worker logs `Schedule disabled`. A dry-run for Saint Laurent's
    backfill returns `5 terms, backfill, live_disabled`.
  - check_docs and sanitize `--all`: ok.
- **Acceptance criteria 1–3:** pass.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
