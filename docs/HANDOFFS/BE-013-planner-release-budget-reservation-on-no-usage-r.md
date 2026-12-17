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
