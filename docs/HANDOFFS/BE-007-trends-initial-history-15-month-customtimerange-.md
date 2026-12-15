# BE-007: Trends initial history: 15-month customTimeRange instead of today 5-y (D-013)

Task card: [docs/AGENT_QUEUE/BE-007.md](../AGENT_QUEUE/BE-007.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** D-013 (owner, 2026-12-15) favours short-term
  windows and replaces the five-year backfill. Initial history becomes one Trends pull
  over the last 15 months, enough for the 13-month seasonal minimum.
- **Scope:**
  - In `providers/trends.py`, a backfill sends
    `customTimeRange="<today-15 months> <today>"` (`YYYY-MM-DD YYYY-MM-DD`, UTC)
    instead of `timeRange=today 5-y`. Refresh stays `today 3-m`.
  - Normalization handles the weekly resolution this returns.
  - The fixture input-snapshot test is updated.
  - Update the Trends source note and the ROADMAP "Planned in BE-007" text to
    describe the current behaviour.
- **Exclusions:** no schema change, and no re-running of existing backfills.
- **Acceptance criteria:**
  1. An input-snapshot test proves backfill sends a 15-month `customTimeRange` and no
     `timeRange`.
  2. Refresh is unchanged.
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
