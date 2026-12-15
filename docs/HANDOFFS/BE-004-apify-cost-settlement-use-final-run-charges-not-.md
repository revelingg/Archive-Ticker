# BE-004: Apify cost settlement: use final run charges, not the terminal-state snapshot

Task card: [docs/AGENT_QUEUE/BE-004.md](../AGENT_QUEUE/BE-004.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** the M3a budget guard must count what
  Apify actually charges. The live verification on 2026-12-15 (run
  `stbQVH4A3qESWO28v`, Dior Jeans backfill) recorded **$0.00005**. Apify's final
  `usageTotalUsd` is **$0.00605**: one $0.006 result event plus a $0.00005 start
  event. The client reads `usageTotalUsd` in the poll response that first shows
  `SUCCEEDED`, which is before the result event is posted. Every run is undercounted
  by about $0.006, so the monthly cap would be overrun. Claude corrected that row by
  hand in the local database.
- **Background:** D-011; ROADMAP M3a spend safety; BE-003 sections 4 and 5.
- **Facts from the live run record** (`GET /v2/actor-runs/{id}`):
  - `pricingInfo.pricingModel=PAY_PER_EVENT`.
  - `pricingInfo.pricingPerEvent.actorChargeEvents.<event>.eventPriceUsd`.
  - `chargedEventCounts` / `accountedChargedEventCounts`, keyed by event name.
  - `eventUsage.<event>.eventTotalUsd`.
  - `usageTotalUsd` (0.00605 once final).
  - The dataset holds 1 item.
- **Scope (included):**
  1. Fetch the dataset first, then re-read the run (`GET actor-runs/{id}`) before
     settling cost.
  2. Compute the settled cost as the **maximum** of:
     - `usageTotalUsd`;
     - the sum of `eventUsage[*].eventTotalUsd`;
     - the dataset item count × the primary event's `eventPriceUsd`, plus each
       one-time event's charge.
  3. If the run record's charges still cover fewer results than the dataset items,
     keep the ceiling: do not settle at the lower figure.
  4. Write nothing persisted from the response apart from the decimal cost.
- **Explicit exclusions:**
  - No schema change.
  - No change to admission rules.
  - No social Actors.
- **Error and failure behavior:**
  - If the re-read fails, keep the reservation at its ceiling (cost stays unknown).
  - Never settle below a figure already observed.
- **Security, privacy:** the token never appears in errors, logs or runs (the existing
  tests stay green). Fixtures are synthetic and labelled `__fixture`.
- **Acceptance criteria:**
  1. A fixture reproducing the live sequence settles at 0.00605, not 0.00005. In that
     sequence, the terminal poll shows 0.00005 and the re-read shows 0.00605 with
     `eventUsage`.
  2. A re-read with charges lagging the dataset count keeps the ceiling.
  3. A failed re-read keeps the ceiling, and the run is still recorded.
  4. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok. The Apify Trends source note's Cost line states the
     verified behavior.
- **Required tests:** the cases above, in `tests/test_collection__fixture.py` or a
  new `__fixture` test. Claude re-runs the postgres suite.
- **Branch:** continue on `codex/BE-003-m3a-apify-trends`. Do not commit.
- **Approval gates:** none. There are no live calls; Codex has no network.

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
