# BE-006: Deferred Apify cost settlement for runs that succeeded at their ceiling

Task card: [docs/AGENT_QUEUE/BE-006.md](../AGENT_QUEUE/BE-006.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** the budget guard must reflect real spend.
  - In the BE-005 live runs, all three social runs settled at their ceilings because
    billing still lagged at the post-fetch re-read.

    | Run | Recorded ceiling | Actual Apify charge |
    |---|---|---|
    | `ig_posts` | $0.063 | $0.052 |
    | `ig_details` | $0.0191 | $0.0027 |
    | `tiktok` | $0.50 | $0.075 |

  - A TikTok run therefore holds $0.50 of a $1 budget for the rest of the month.
- **Background:** BE-004 (settlement rule) and BE-005 (`reconcile`, and
  `provider_run_id` in `request_json`).
- **Scope:**
  1. Extend `python -m app.worker reconcile`, or add a `settle` step that it also
     runs. For each Apify run whose `request_json.reserved` is still true and that has
     a `provider_run_id` (succeeded or failed):
     - re-read the provider run, outside any DB transaction;
     - apply the BE-004 rule (`_settled_cost`), using the stored `records_seen` or
       the dataset count;
     - when the rule settles, write the cost and set `reserved=false` under the lock.
     The command is idempotent and never re-ingests or dispatches.
  2. The scheduler runs this settlement step before each scheduled collection batch.
  3. A run that still can't be settled keeps its ceiling. After 24 hours, record a
     warning in `warnings_json` (`settlement_pending`).
- **Exclusions:**
  - No schema change.
  - No new sources.
  - No live calls (Codex has no network).
- **Acceptance criteria:**
  1. Fixture: a succeeded run at a $0.50 ceiling, with a provider re-read of 20
     results plus 1 start, settles to 0.075 and clears `reserved`. A second invocation
     changes nothing.
  2. Billing that still lags keeps the ceiling. After 24 hours it adds the warning,
     once.
  3. A failed re-read, or a run without an ID, changes nothing.
  4. The budget guard admits a new run after settlement frees the reservation.
  5. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok. README and ARCHITECTURE describe the step.
- **Verification by Claude:** run PostgreSQL. Then run `reconcile` live against the
  three BE-005 runs, expecting about 0.052, 0.0027 and 0.075.
- **Branch:** `codex/BE-005-m3b-social`. Do not commit.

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
