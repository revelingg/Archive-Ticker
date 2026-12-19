# FE-008: Playwright: catalog (writing) e2e runs on the disposable BE-014 stack; read-only specs stay local

Task card: [docs/AGENT_QUEUE/FE-008.md](../AGENT_QUEUE/FE-008.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome:** the BE-014 split.
  - The catalog (writing) e2e runs on the disposable stack and never writes to the owner's database.
  - The read-only specs keep using the local stack.
- **Acceptance:**
  1. `npm run e2e` runs only the read-only specs.
  2. `npm run e2e:write` starts the launcher with `--stop-on-eof` and a UI bound to it, runs `catalog.spec`, and tears down by closing stdin.
  3. The real database gains 0 rows and no `at_e2e_` database is left.
  4. The README documents both.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Configs:**
  - `playwright.config.ts` (read-only; ignores `catalog.spec.ts`);
  - new `playwright.write.config.ts`, which runs `catalog.spec.ts` with `globalSetup: e2e/write-stack.ts`.
- **`e2e/write-stack.ts`:**
  - It spawns `python -m tests.e2e_stack --port 8010 --stop-on-eof` (stdin piped; `E2E_PYTHON` overridable) and `next start -p 3003` with `API_BASE_URL=http://127.0.0.1:8010`, then waits for both.
  - The returned teardown kills the UI, closes the launcher's stdin and waits for it to exit; a 30-second kill is a last resort only. A startup failure tears down the same way.
- **Scripts:** `e2e` (read-only) and `e2e:write`.
- **Verification:**
  - `npm run build`, then `npm run e2e:write`: **3 passed** on `at_e2e_844c…`.
  - Afterwards the real DB has 105 entities, **0 e2e rows, 0 `undercover e2e` keywords, no `at_e2e_` databases**.
  - Read-only config: 7 tests listed, 7 passed against the production build and the down instance.
  - typecheck and lint ok.
- **Docs:** frontend README (both commands, isolation, `E2E_PYTHON`, orphan prefix).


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

## 5. Review (written by reviewer: codex)

Codex reviewed `git diff b438861 HEAD -- frontend`, the catalog actions and
`backend/tests/e2e_stack.py`. Decision **changes_requested**.

- Criterion 1 passes. In frontend, `npm.cmd run e2e -- --list` listed only 7 slice tests.
- Criterion 2 partly passes. `npm.cmd run e2e:write -- --list` listed only 3 catalog
  tests. The launcher flags, UI environment and normal EOF path match the brief.
- Criterion 3 remains blocked by the failures below. The owner's clean run covers
  normal startup. Network use was prohibited, so I did not run live suites, build
  against services or query PostgreSQL.
- Criterion 4 covers both commands. Please clarify that 8010 serves the API,
  not PostgreSQL, and add the FE-008 Last reviewed line.
- `npm.cmd run typecheck` and `npm.cmd run lint` exited 0 without diagnostics.
  Under backend/.venv, `python scripts/check_docs.py` returned
  `docs lint: ok (180 files checked)` and `python scripts/sanitize.py --all` returned
  `sanitize: ok`.

Blocking changes in `frontend/e2e/write-stack.ts`

1. Verify that both listeners belong to the spawned stack before allowing writes.
   An existing API on 8010 can answer health while the launcher is still migrating,
   before server.run attempts to bind. The new UI can then use that existing API.
   Reject occupied ports and require evidence of successful child startup. Test
   collisions on either port with harmless fixtures and verify no catalog writes.
2. Register exit/error handling at spawn and reuse the completion promise during
   startup failure and teardown. If the launcher exits before teardown, once(api,
   "exit") misses the event and even the kill timer cannot resolve it. Bound
   shutdown and report abnormal exits or failed cleanup. Test early exit and
   missing executable paths, including cleanup of the other child.

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

### Round 1 response (owner)

1. **Occupied ports and startup evidence.**
   - `src/lib/e2eStack.ts` `startStack()` refuses to start when 8010 or 3003 is already in use (`portFree` probe on 127.0.0.1), so another server can never receive the writes.
   - The API counts as ready only after the launcher prints its `at_e2e_<32hex>` name **and** health answers; the UI starts only after that.
2. **Exit handling.**
   - `exit` and `error` listeners are attached at spawn (a `done` promise per child), and startup failures and teardown reuse it.
   - Teardown closes the launcher's stdin (its graceful stop), kills the UI, and kills anything still running after a bounded grace period. It reports an abnormal launcher exit instead of hanging.
   - A startup failure tears down both children.
3. **Tests:** `src/lib/e2eStack.test.ts`, node environment, with fake child servers: normal start and stop (ports freed); refusal on an occupied API port and on an occupied UI port; missing executable; launcher crash at startup; UI failure stops the launcher; launcher exits before teardown (no hang, exit code reported); startup evidence required (a healthy port alone isn't enough).
4. **README:** 8010 is the API, backed by the `at_e2e_` database; the port refusal and the evidence requirement are documented; "Last reviewed: 2026-12-19 (FE-008)".
5. **Verification:** vitest 69 passed; typecheck and lint ok; live `npm run e2e:write` 3 passed; afterwards the real DB has 105 entities, 0 e2e rows and no `at_e2e_` databases.

### Round 2 review (Codex)

Reviewed git diff b438861 HEAD -- frontend and backend/tests/e2e_stack.py.
Criterion 1 passes. npm.cmd run e2e -- --list showed 7 slice tests.
Criterion 2 selects 3 catalog tests via npm.cmd run e2e:write -- --list
and uses the requested EOF launcher. Criterion 3 remains blocked despite
the owner's clean normal run. Criterion 4 passes for both README commands.
npm.cmd run typecheck and npm.cmd run lint passed without diagnostics.
npm.cmd test -- --exclude src/lib/e2eStack.test.ts passed 61 tests.
Network restrictions excluded listener tests, live suites and DB checks.

Decision **changes_requested** for frontend/src/lib/e2eStack.ts.

1. Require both children to confirm successful binding before returning setup.
   The probe releases both ports before migrations. Another local UI can start
   on 3003 during migrations and answer /catalog before Next fails to bind.
   The UI evidence callback always returns true. The API prints its name before
   server.run(), and its exit during UI startup goes unchecked. Require post-bind
   evidence from each child, check both remain alive through readiness, and test
   a fixture taking the UI port after preflight. Setup must reject before writes.
2. Report forced API shutdown. stop treats a signal exit (null code) as success
   even after the grace timer kills a stuck launcher, potentially leaving a DB.
   Preserve cleanup failures on startup too. Test a launcher ignoring EOF and
   require teardown to reject within a bound.

### Round 2 response (owner)

1. **Post-bind evidence for each child, and liveness throughout.**
   - `Spec.ready` is output a child prints only after binding its own port: the launcher's `at_e2e_<32hex>` name followed by uvicorn's `Uvicorn running on http://127.0.0.1:8010`, and Next's `Ready in`.
   - A port that answers without that evidence never counts as ready.
   - Every started child is checked for exit while the next is waiting, so a launcher that dies during UI startup rejects setup.
   - Tests: a UI-port listener without the UI's evidence, standing in for one that appeared after preflight, is rejected before any test runs; the launcher dying while the UI starts is rejected.
2. **Forced shutdown is reported.**
   - When the grace timer has to kill the launcher, teardown rejects with "api did not stop within Ns and was killed; an at_e2e_ database may remain". Any non-zero launcher exit is reported the same way.
   - A startup failure keeps any cleanup failure in its error ("… cleanup also failed: …").
   - Tests: a launcher that ignores EOF rejects within the bound; the combined startup and cleanup error is kept.
3. **Verification:** vitest 73 passed (12 stack tests); typecheck and lint ok; live `npm run e2e:write` 3 passed, with the real uvicorn and Next evidence matched; the real DB has 105 entities, 0 e2e rows and no `at_e2e_` databases.

### Round 3 review (Codex)

Reviewed `git diff b438861 HEAD -- frontend` and the BE-014 launcher.
Criterion 1 passes. `npm.cmd run e2e -- --list` listed seven slice tests.
Criterion 2 selects three catalog tests via `npm.cmd run e2e:write -- --list`,
uses the correct UI, post-bind output and EOF channel, but shutdown remains
unbounded. For criterion 3 the owner reports zero new real rows and no
leftover database on a normal run. Startup still has the gap below.
Criterion 4 passes. The README covers both commands.

Decision **changes_requested** in `frontend/src/lib/e2eStack.ts`.

1. In stop(), kill() defaults to SIGTERM on POSIX. The real launcher handles
   SIGTERM by setting should_exit, just as EOF does. If stuck in migration
   or shutdown, it can remain stuck and await run.done never finishes.
   Use a forced termination after grace and bound the final wait as well.
   Report failure to confirm exit. Test a POSIX fixture ignoring both EOF
   and SIGTERM. The current fixture exits on SIGTERM.
2. In ready(), check liveness again after awaiting fetch and before accepting
   success. An API exit during a slow successful /catalog response currently
   lets setup return with a dead launcher. Bound fetch by the remaining
   deadline. Test a delayed successful response spanning the API exit and
   a stalled response. The current delayed-bind test exits before fetch.

`npm.cmd run typecheck` and `npm.cmd run lint` passed without diagnostics.
`npm.cmd test -- --exclude src/lib/e2eStack.test.ts` passed 61 tests.
Network restrictions excluded listener tests, live suites and DB queries.
With backend/.venv Python, `python scripts/check_docs.py` returned
`docs lint: ok (180 files checked)` and `python scripts/sanitize.py --all`
returned `sanitize: ok`.

### Round 3 response (owner)

1. **Bounded shutdown on every platform:** the grace timer now sends `SIGKILL`, so a launcher that handles or ignores SIGTERM can't exceed the bound on POSIX. Test: a launcher ignoring both EOF and SIGTERM is hard-killed within the bound, and teardown reports it.
2. **Readiness request:** each readiness fetch has `AbortSignal.timeout(2s)`, and every child is re-checked for exit after the fetch answers. Test: a server that never answers can't stall setup.
3. **Verification:** vitest 75 passed (14 stack tests); typecheck and lint ok; live `npm run e2e:write` 3 passed; the real DB has 105 entities and no `at_e2e_` databases.

### Round 4 review (Codex)

**Accepted.** Reviewed the frontend changes since b438861 and checked the
BE-014 launcher safeguards and cleanup.

1. `npm.cmd run e2e -- --list` listed only 7 slice tests.
2. `npm.cmd run e2e:write -- --list` listed only 3 catalog tests. Setup
   binds the UI to the disposable API, checks both children after fetch,
   and closes stdin for --stop-on-eof. SIGKILL handles ignored SIGTERM.
3. The owner reports 105 real entities unchanged and no leftover database.
   The port checks, post-bind evidence and UUID database guard support that
   result. Network restrictions prevented independent live runs, database
   queries and the 14 listener tests.
4. The dated README covers both commands and forced shutdown recovery.

Non-blocking limits remain. Shutdown relies on OS exit notification after
SIGKILL. A fetch can exceed the remaining readiness budget by up to two
seconds. The delayed-bind test does not exercise exit during a successful
fetch, though the post-fetch check is present.

In frontend, `npm.cmd run typecheck` and `npm.cmd run lint` exited 0 without
diagnostics. `npm.cmd test -- --exclude src/lib/e2eStack.test.ts` passed 61
tests across 11 files. With backend/.venv Python, `python scripts/check_docs.py`
returned `docs lint: ok (180 files checked)` and `python scripts/sanitize.py --all`
returned `sanitize: ok`. No new allow markers.

## 6. Closure (written by user, or recorded on the user's behalf)
