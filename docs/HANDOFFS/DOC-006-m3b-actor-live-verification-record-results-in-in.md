# DOC-006: M3b Actor live verification: record results in Instagram and TikTok source notes

Task card: [docs/AGENT_QUEUE/DOC-006.md](../AGENT_QUEUE/DOC-006.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** on 2026-12-15 the owner asked for the social
  Actors to be tested live with the Dior Jeans term on the free plan, "to see if those
  endpoints work". All four ran. This task records the results where M3b will read them.
- **Scope:**
  - Live-verification results, measured costs and the returned personal fields in
    `apify-instagram.md` and `apify-tiktok.md`.
  - The TikTok $0.50 minimum charge cap and what it means for the budget guard.
  - The untrusted Instagram `postsCount=0`.
  - The ROADMAP M3a status.
- **Exclusions:** no code. Reddit was not run.
- **Acceptance criteria:**
  1. The notes match the run records: run IDs were checked by Claude, and costs come
     from the final `usageTotalUsd`.
  2. No personal data appears in the docs: no handles other than the brand account
     `dior`, and no captions.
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
