# BE-013: Planner: release budget reservation on no-usage refusals; catalog e2e cleanup without manual DB deletes

Task card: [docs/AGENT_QUEUE/BE-013.md](../AGENT_QUEUE/BE-013.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

1. **Reservation release.**
   - On 2026-12-17 the first live planner call returned HTTP 429 `insufficient_quota` (no credits on the owner's OpenAI account). The $0.42 reservation was retained, as designed for unknown usage, but nothing was billed.
   - Release the reservation, and record the outcome in the ledger, when OpenAI returns a definitive pre-processing refusal: 401, 403, 404 model not found, 429 `insufficient_quota` or rate-limit, or a 400 that rejects the request. Keep retaining it for timeouts, network errors and 5xx, where usage is unknown.
   - Surface a sanitized reason to the CLI, for example "OpenAI account has no credits", never the raw body or the key.
   - Settle the one retained row from 2026-12-17 through the same code path, or a one-off documented step, not a manual DB edit.
2. **E2E cleanup.**
   - Catalog e2e runs leave "E2E Test Label …" entities and "undercover e2e …" keywords. A scoring run then scores them and they appear on the board. The owner approved a one-time manual delete today (29 entities, 58 keywords, 81 scores).
   - Propose and implement the smallest safe mechanism that lets the e2e suite clean up after itself, for example a workspace-scoped `DELETE` for manual-origin entities with no observations, or a test-only cleanup. Never delete seed or discovered entities.
- **Acceptance:** tests for each refusal class (released or retained), the sanitized message and the cleanup guard (seed entities are refused); docs (API_CONTRACTS if there's an endpoint, DATA_POLICY ledger note); pytest including PostgreSQL; alembic check.

## 2. Acknowledgement and plan (written by owner: codex)

**Restated outcome** — Record confirmed no-usage refusals at zero cost, preserve uncertain charges, give safe CLI feedback, document reconciliation of the December 17 call and prevent catalog test residue.

**Ambiguities** — The historical call ID is unspecified. Require a verified unique match before settlement. Playwright currently targets a running stack and also writes a keyword on a seed. Claude owns the frontend runner integration and should coordinate that step separately.

**Git state** — Clean on `claude/FE-007-chart-ranges`, matching the card.
**Proposed plan**

1. In `backend/app/providers/planner.py` classify request rejection (400), 401, 403, model-not-found 404 and quota or rate-limit 429 using fixed safe reasons. In `services/plans.py` commit zero tokens and zero USD through `repositories/plans.py` before raising the sanitized CLI error. Use the existing zero/zero ledger pair for confirmed no usage. Preserve known usage settlement and retain reservations for ambiguous responses, missing usage, transport failures, timeouts and 5xx.
2. Document a one-off invocation of the same guarded repository settlement for the verified December 17 quota refusal. Require exact ID, UTC date, model, $0.42 amount and both token counts still null. Fail closed on mismatch or repeat. No live writes during dispatch.
3. Provide a backend test-only API launcher under `backend/tests/` using an isolated temporary database seeded with the catalog fixtures, with no production database fallback. Discard only the temporary store on teardown. No delete endpoint or entity matching by prefix. Test refusal to target existing or seeded stores, persistence of the original seed and absence of both new entities and Undercover keywords on a fresh run. Coordinate Playwright startup and routing with Claude before implementation.
4. Extend `backend/tests/test_plans__fixture.py` with mocked refusal and retention cases, CLI redaction, ledger state, budget reuse and historical guards. Update DATA_POLICY, DATABASE and test instructions with BE-013 review dates. Run Ruff lint and format checks, type checking, pytest including local PostgreSQL, migration checks including alembic check, docs checks and sanitization. Report unavailable checks explicitly.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-17: steps 1, 2 and 4 approved; step 3 moved out of scope.**
  1. **Approved as written:**
     - Refusals are classified and recorded at zero, with fixed safe reasons.
     - Uncertain outcomes keep the reservation.
     - The historical settlement for 2026-12-17 runs through the same guarded path. It needs an exact match (UTC date, model, $0.42, null token counts) and fails closed on a repeat. Since the live write happens outside the dispatch, add a documented CLI command, for example `python -m app.worker settle-refusal --id <uuid>`, and Claude runs it after acceptance.
  2. **Step 3 (e2e isolation) moves to its own card.**
     - The slice e2e reads real local data (Dior Jeans' two search series), while only the catalog e2e writes. An isolated temporary stack suits the catalog specs, but a Playwright project split and the startup wiring are needed first; Claude will brief that separately.
     - Don't implement any e2e launcher in BE-013. Remove step 3 from §4 and the acceptance list.

## 4. Completion report (written by owner)

- **Summary** ? Confirmed refusals commit zero tokens and cost before a fixed CLI error. Uncertain usage stays reserved. Both paths for refusal settlement guard pending token counts.
- **Files and diff** ? `git diff` shows backend/app/{providers/planner,repositories/plans,services/plans,worker}.py, backend/tests/test_plans__fixture.py, README.md, docs/DATABASE.md, docs/DATA_POLICY.md and coordination records. No additions or deletions of files.
- **Checks** ? Used backend/.venv/Scripts on PATH because the default Python alias was inaccessible. From backend:
  - `ruff check .` ? All checks passed!
  - `ruff format --check .` ? 65 files already formatted
  - `mypy app tests` ? Success: no issues found in 56 source files
  - `pytest -m "not postgres" -q --tb=short` ? 86 passed, 77 deselected, 1 warning, 6 errors (PermissionError in temporary directory setup).
  - `pytest -m "not postgres" -q --tb=short --basetemp ".pytest_cache/be013-$([guid]::NewGuid())"` ? 92 passed, 77 deselected, 1 warning in 4.53s (Starlette httpx deprecation).
  - `alembic upgrade head --sql > $null` ? exit 0.
- **Verification pending** ? Dispatch prohibits network connections. Claude to run PostgreSQL-inclusive `pytest` and `alembic check` before acceptance. HTTP and ledger tests use synthetic fixtures. No live calls or settlement.
- **Deviations** ? None. The CLI requires the independently verified model alongside the UUID because neither historical identifier was supplied. Claude to verify the unique refusal and run the README command after acceptance.
- **Docs updated** ? README test and reconciliation instructions, DATABASE ledger semantics and DATA_POLICY refusals. From root, `python scripts/check_docs.py` ? docs lint: ok (140 files checked). `python scripts/sanitize.py --all` ? sanitize: ok. No markers added.

### Revision 1, 2026-12-17

The repository guard and README now require exactly $0.4223072. The historical
CLI fixture accepts that amount once and rejects both $0.42 and $0.41.
Using backend/.venv/Scripts on PATH from backend, the checks returned

- `ruff check .` — All checks passed!
- `ruff format --check .` — 65 files already formatted
- `mypy app tests` — Success: no issues found in 56 source files
- `pytest -m "not postgres" -q --tb=short --basetemp ".pytest_cache/be013-$([guid]::NewGuid())"` — 92 passed, 77 deselected, 1 warning in 4.52s (Starlette httpx deprecation).
- `alembic upgrade head --sql > $null` — exit 0.

Network access was prohibited. PostgreSQL tests and `alembic check` remain
for Claude to rerun. No live settlement attempted.

## 5. Review (written by reviewer: claude)

- **Re-run:** pytest 169 passed, including PostgreSQL; `alembic check` clean.
- **Code:** refusal classification is conservative. Only known 4xx bodies with no `usage` or `choices` settle at zero; a non-JSON body falls through to the retained path.
- **Live settlement attempted:** the ledger has exactly one row: `d2a1c66f-9008-432c-88bc-4cbcf5a7eb52`, 2026-12-17 07:52 UTC, `gpt-4.1-mini`, usd **0.422307200000**, null tokens. `settle-refusal` returned "No matching pending planner reservation" (twice).
- **Decision: changes_requested.**
  1. **Blocking (the requester's brief error):** the historical guard compares `usd == Decimal("0.42")`, but the real reservation is the exact `cost(context_tokens, MAX_OUTPUT)` = **0.4223072** (1,047,576 × $0.40/M + 2,048 × $1.60/M). My brief rounded it to "$0.42". Match the exact stored amount, `Decimal("0.4223072")`. Add a test using that exact value, and one showing a rounded-but-different amount (0.42) is refused, so the guard stays exact.
### Round 2 review (Claude)

- **Fix verified:** the guard now matches `Decimal("0.4223072")` exactly, and tests cover both the exact and the rounded case. pytest 169 passed, including PostgreSQL; ruff and mypy clean.
- **Live settlement:** `settle-refusal --id d2a1c66f-9008-432c-88bc-4cbcf5a7eb52 --model gpt-4.1-mini` printed "Planner refusal settled at zero cost". The ledger row now reads usd 0, tokens 0/0, so the $10 cap is fully available again. A repeat run is refused ("No matching pending planner reservation").
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)
