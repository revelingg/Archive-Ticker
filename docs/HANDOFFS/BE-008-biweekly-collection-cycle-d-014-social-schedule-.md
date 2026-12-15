# BE-008: Biweekly collection cycle (D-014): SOCIAL_SCHEDULE biweekly default, Trends refresh today 1-m

Task card: [docs/AGENT_QUEUE/BE-008.md](../AGENT_QUEUE/BE-008.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** D-014 (owner, 2026-12-15): "every 2 weeks the
  scrapers go out and rescrape". Trends are judged on sub-30-day windows.
- **Scope:**
  1. **`SOCIAL_SCHEDULE`** accepts `biweekly`, `weekly` or `daily`, and defaults to
     **`biweekly`**.
     - Biweekly means one cycle every 14 days. Anchor it to a fixed UTC epoch Monday,
       so restarts don't shift it.
     - The cycle runs, in order:
       - `reconcile` (settlement);
       - Trends refresh for monitored entities;
       - the social collections.
  2. **The Trends refresh uses `timeRange=today 1-m`** (daily resolution). Backfill
     stays the BE-007 15-month `customTimeRange`.
  3. **Docs and config:**
     - Update `.env.example`, `docker-compose.yml`, README, ARCHITECTURE, the ROADMAP
       M3b cadence text and the cost estimate (a biweekly cycle at about $0.26 a cycle
       is about $0.60 a month for social), and the Trends source note.
- **Exclusions:**
  - No scoring. The 14-vs-14 windows are M4.
  - The scheduler stays off unless `WORKER_SCHEDULE_ENABLED=true`.
- **Acceptance criteria:**
  1. Scheduler tests prove the 14-day anchor, the order of steps, and that weekly and
     daily still work.
  2. A refresh input-snapshot test shows `today 1-m`.
  3. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok.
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
