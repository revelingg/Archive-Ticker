# DOC-008: D-013: short-term trend windows (30 vs 90 days), recency-first collection, news-style evidence feed

Task card: [docs/AGENT_QUEUE/DOC-008.md](../AGENT_QUEUE/DOC-008.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** record the owner's 2026-12-15 direction on
  trend windows, recency and news-style evidence as D-013, and align ROADMAP and
  PRODUCT.
- **Scope:**
  - D-013 in DECISIONS.
  - ROADMAP: the M3a history rule and the M4 outcome.
  - PRODUCT question 5.
- **Acceptance criteria:**
  1. D-013 quotes the owner.
  2. The 30 vs 90 headline, recency-first collection, seasonality kept as context
     (reconciled with D-010), drivers, and creator triggers are stated without
     contradicting other docs.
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
