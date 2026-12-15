# DOC-009: D-014: discovery-first from seeds; sub-30-day windows (14 vs 14 days); biweekly collection cycle

Task card: [docs/AGENT_QUEUE/DOC-009.md](../AGENT_QUEUE/DOC-009.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** record the owner's 2026-12-15 direction as
  D-014: discovery-first from seeds, 14-vs-14-day windows, and a biweekly cycle with
  a "what's moving now" report.
- **Scope:**
  - D-014 in DECISIONS.
  - ROADMAP: M4 and M6.
  - PRODUCT question 5.
  - The schedule change itself is code (BE-008).
- **Acceptance criteria:**
  1. D-014 quotes the owner and states exactly what it supersedes in D-013.
  2. No doc still names 30 vs 90 as the headline.
  3. check_docs and sanitize pass.

## 2. Acknowledgement and plan (written by owner: claude)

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

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
