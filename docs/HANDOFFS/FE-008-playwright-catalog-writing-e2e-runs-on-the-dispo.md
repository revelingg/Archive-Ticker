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

## 6. Closure (written by user, or recorded on the user's behalf)
