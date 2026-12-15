# DOC-010: DISCOVERY.md: seed graph, AI query expansion, signal roles, extraction, scaling tiers

Task card: [docs/AGENT_QUEUE/DOC-010.md](../AGENT_QUEUE/DOC-010.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** the owner, on 2026-12-15: "this is a
  comphrensive AI search that means you as the model are responsible for broading the
  horrizon ... eventually were gonna scale thia past just dior or hedi and itll be all
  the designers in the seed and their related aliases etc being scraped and aggregated
  on". Record the discovery design that M4 and M6 will build, grounded in the
  2026-12-15 pilots.
- **Scope:**
  - The new `docs/DISCOVERY.md` and its docs-index entry.
  - The ROADMAP M6 link.
- **Pilot evidence** (scratchpad analysis; only minimized fields were kept, and nothing
  was stored in the database or repo):

  | Run | Results | Final cost |
  |---|---|---|
  | Targeted Dior Jeans scrape | 7 runs | $2.83 |
  | Blind seed-level scrape | 5 runs | $0.79 |
  | Instagram keyword reels (run `ig_reels_kw`, 12 keywords) | 63 reels | $0.164 |

- **Acceptance criteria:**
  1. The design is consistent with D-011 to D-014 and DATA_POLICY: no author data,
     and Instagram hashtag totals are marked unusable.
  2. It is marked as proposed, not implemented.
  3. The tier costs are labelled as estimates, and the budgets as owner decisions.
  4. check_docs and sanitize pass.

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
