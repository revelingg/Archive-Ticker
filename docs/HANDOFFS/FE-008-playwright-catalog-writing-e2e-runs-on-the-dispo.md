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

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
