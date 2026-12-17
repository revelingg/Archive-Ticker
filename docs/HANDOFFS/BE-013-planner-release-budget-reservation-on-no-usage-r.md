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
