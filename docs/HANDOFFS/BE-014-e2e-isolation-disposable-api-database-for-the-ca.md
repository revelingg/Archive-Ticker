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
