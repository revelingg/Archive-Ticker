# BE-014: E2E isolation: disposable API + database for the catalog (writing) e2e; read-only specs stay on the local stack

Task card: [docs/AGENT_QUEUE/BE-014.md](../AGENT_QUEUE/BE-014.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome:** the catalog e2e, which creates entities and adds keywords to the seeded Undercover, never writes to the owner's local database again. On 2026-12-17 the owner approved a one-time manual delete of its residue (29 entities, 58 keywords, 81 scores).
- **Design (agreed split):**
  - **Codex (this card):** a backend e2e launcher, for example `python -m tests.e2e_stack` or `backend/scripts/e2e_api.py`.
    - It creates a fresh, uniquely named PostgreSQL database (or schema) on the local server, migrates it to head, seeds the catalog fixtures (the 104 designers and their aliases), and serves the API on a given port, for example 8010.
    - It drops that database on exit or on the next start.
    - It refuses to point at the configured application database, guarded by both name and URL comparison.
    - No delete endpoint and no prefix-based cleanup.
  - **Claude (a follow-up FE card):** Playwright projects. The `write` project runs `catalog.spec` against a Next server whose `API_BASE_URL` is the launcher port; the `read` project runs `slice.spec` against the normal local stack.
- **Acceptance:**
  1. The launcher starts, serves `/api/v1/health` and `/api/v1/entities` (with Undercover), and drops its database on exit.
  2. It refuses the app database.
  3. Two consecutive runs start clean.
  4. Tests cover the guard and the lifecycle.
  5. README test instructions are updated.
  6. pytest (including PostgreSQL) and `alembic check` pass.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Give the writing catalog spec a fresh seeded PostgreSQL database and loopback API per run. Claude owns Playwright routing. Read-only specs keep the local stack.
- **Ambiguities / conflicts found:** Local database creation privileges are unverified. Fail closed if unavailable. No existing residue cleanup or changes to permissions. A forced process kill may leave an orphan, which later runs must never reuse or sweep.
- **Git state observed:** Clean on `claude/FE-007-chart-ranges`, matching the card.
- **Plan (files, steps, tests, risks):**
  1. Add `backend/tests/e2e_stack.py` with a selectable port (default 8010). Derive a UUID database on local PostgreSQL via a maintenance connection. Reject nonlocal or ambiguous connection overrides, matching application database names or normalized URLs, and unexpected effective targets before writes.
  2. Track successful creation, pass the verified connection to Alembic upgrade head and seed the 104 designers and aliases with the existing repository. Bind the API exclusively to this database before serving on loopback. Close connections and drop only the exact database created by this run in finally, including startup failure and graceful interruption. Recheck guards before teardown.
  3. Add `backend/tests/test_e2e_stack.py` for refusal before side effects, creation failure, startup failure and two PostgreSQL runs. Check health, Undercover, a fixture write absent on restart, distinct names and removal after each shutdown.
  4. Update README test instructions with prerequisites, invocation, port and shutdown. Run backend Ruff lint and format checks, type checking, full pytest including PostgreSQL, migration checks including alembic check, docs lint and sanitization. Report any environment limits.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-17: approved as written.**
  - **Fail closed when CREATE DATABASE privileges are missing:** yes. If the local role lacks them, report it in §4 rather than changing permissions; that would be an owner decision.
  - **Orphans:** never reuse or sweep them. Do name them with a recognisable prefix (for example `at_e2e_<uuid>`), so an owner can find any leftover by hand.
  - **Port:** default 8010, overridable, loopback only.

## 4. Completion report (written by owner)

- Created `backend/tests/e2e_stack.py` and `backend/tests/test_e2e_stack.py` (inspect both untracked files directly). See `git diff` for README and coordination edits. No deletions or plan deviations.
- The launcher pins loopback, checks the URL and database names, migrates and seeds a fresh UUID database, overrides the API connection and disposes it before exact-name cleanup. Forced termination may leave an orphan.
- Backend virtual environment, from backend, after correcting mock setup, designer count (seed includes a garment), import resolution and Ruff import order
  - `python -m tests.e2e_stack --help` showed --port. `pytest tests/test_e2e_stack.py -q --tb=short` gave 4 passed, 1 warning in 3.32s.
  - `ruff check .` All checks passed! `ruff format --check .` 67 files already formatted. `mypy app tests` Success: no issues found in 58 source files.
  - `alembic check` No new upgrade operations detected. `alembic upgrade head --sql` exited 0.
  - `pytest -q --tb=short` 163 passed, 1 warning, 10 errors in 40.12s (PermissionError in temporary fixtures). `pytest -q --tb=short --basetemp=".pytest_cache/be014-$([guid]::NewGuid())"` 173 passed, 1 warning in 40.51s including PostgreSQL. Starlette warns about deprecated httpx TestClient integration.
- Real PostgreSQL and in-process TestClient verified health, 104 designers including Undercover, write isolation and teardown twice. Simulated creation denial and seed failure. No live HTTP or Playwright run under dispatch network restrictions. Claude owns frontend routing and live integration.
- README updated. From root `python scripts/check_docs.py` docs lint: ok (148 files checked). `python scripts/sanitize.py --all` sanitize: ok. One sanitize: allow marker covers the guarded teardown statement for this run's successfully created database only.

### Revision 1 (Codex)

- Updated both backend test files and README. Run with `--stop-on-eof` and piped stdin, close the pipe and wait for exit before runner teardown. SIGBREAK also requests graceful shutdown. Hard kills still risk orphans.
- Real Windows subprocess tests waited for Uvicorn startup, closed stdin or sent CTRL_BREAK_EVENT to a new process group, checked exit 0 and verified removal in pg_database. No frontend changes.
- From backend with the virtual environment active, `pytest tests/test_e2e_stack.py -q --tb=short --basetemp=".pytest_cache/be014-$([guid]::NewGuid())"` gave 6 passed, 1 warning in 6.12s. `pytest -q --tb=short --basetemp=".pytest_cache/be014-$([guid]::NewGuid())"` gave 175 passed, 1 warning in 43.98s (same Starlette deprecation).
- `ruff check .` All checks passed! `ruff format --check .` 67 files already formatted. `mypy app tests` Success: no issues found in 58 source files. `alembic check` No new upgrade operations detected. `alembic upgrade head --sql` exited 0.
- From root with backend Python, `python scripts/check_docs.py` docs lint: ok (180 files checked). `python scripts/sanitize.py --all` sanitize: ok.

## 5. Review (written by reviewer: claude)

- **Guard review:**
  - The name must match `at_e2e_[0-9a-f]{32}`, built from a local, query-free URL that differs from the app DB.
  - `current_database()` is verified before writes and before the drop.
  - The drop runs only for the database this run created. The `sanitize: allow` marker is legitimate.
- **Live run (Windows, local PostgreSQL)** via a harness that started `python -m tests.e2e_stack --port 8010` in its own console group:
  - it created `at_e2e_6964…` and served health and `/entities` (Undercover present);
  - `POST /entities` returned 201 **and the real database gained 0 rows**: isolation works.
- **Decision: changes_requested.**
  1. **Blocking: graceful shutdown on Windows.**
     - `CTRL_BREAK_EVENT` (SIGBREAK, how a Windows console group is stopped) ended the process with **exit code 3, with no cleanup**, leaving `at_e2e_6964…` behind. Claude dropped that one orphan by exact name.
     - Playwright's process teardown is a hard kill on Windows, so as written every run would leave a database.
     - Make shutdown graceful on Windows:
       - (a) handle `SIGBREAK` like SIGINT and SIGTERM, so uvicorn stops and the `finally` cleanup runs;
       - (b) add an explicit stop channel the test runner can use before any kill, for example stopping when **stdin closes** or on a loopback-only `POST /__e2e/shutdown` bound to the launcher, never mounted in the real app.
     - Prefer (b) as the primary path and (a) as a backup.
     - Test: a real subprocess lifecycle that stops through each supported channel and asserts the database is gone, on Windows, where the suite runs.
### Round 2 review (Claude)

- **Live on Windows**, with the launcher in its own console group via a subprocess harness:
  - `--stop-on-eof` with stdin closed: exit 0, **0 leftover databases**;
  - `CTRL_BREAK_EVENT`: exit 0, **0 leftover databases**.
  - One database existed during each run.
- **Suite:** pytest passed, including PostgreSQL and the new subprocess lifecycle tests; ruff and mypy clean; no `at_e2e_` databases remain afterwards.
- **Decision:** accepted. The Playwright routing (the `write` project starts the launcher with `--stop-on-eof` and closes stdin in teardown) is Claude's follow-up FE card.

## 6. Closure (written by user, or recorded on the user's behalf)
