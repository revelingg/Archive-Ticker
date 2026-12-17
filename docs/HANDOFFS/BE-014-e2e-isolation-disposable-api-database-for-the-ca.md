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
