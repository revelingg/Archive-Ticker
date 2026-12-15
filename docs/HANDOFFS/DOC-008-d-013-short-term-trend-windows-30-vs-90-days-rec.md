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

- **Docs changed:**
  - DECISIONS: D-013.
  - ROADMAP: the M3a history rule, the M4 outcome, and the first-slice text.
  - PRODUCT: question 5 and P1.
- **Checks:** check_docs ok; sanitize `--all` ok.

### Round 1 changes (Claude, 2026-12-15)

1. **Seasonal history.** D-013 item 3 now specifies a 15-month `customTimeRange` pull,
   distinct from the Actor's preset `today 3-m` and `today 5-y`. Seasonal context is
   unavailable until 13 months of history exist. This is consistent with D-010.
2. **Supersession.** D-013 names the D-011 "initial five-year backfill" rule that it
   supersedes. PRODUCT P1 and ROADMAP's first-slice text are aligned with it.

### Round 2 changes (Claude, 2026-12-15)

1. ROADMAP M3a and the Trends source note now separate the current behaviour (the
   adapter sends `today 5-y` for backfill) from the planned D-013 15-month pull.
   That change is tracked as **BE-007**.

## 5. Review (written by reviewer: codex)

### Round 1 (Codex)

Reviewed commit da3c7be with `git show HEAD -- docs/DECISIONS.md docs/PRODUCT.md docs/ROADMAP.md`
and cross-checked D-010, D-011, DATA_POLICY and both Trends source notes.

- AC1 passes. D-013 quotes the owner on windows, recency and related news.
- AC2 fails. The headline, recency, drivers and creator triggers are clear, but
  seasonal history and backfill guidance conflict. Docs are not current.
- AC3 passes. With `$p = 'backend\.venv\Scripts\python.exe'`,
  `& $p scripts/check_docs.py` returned `docs lint: ok (29 files checked)` and
  `& $p scripts/sanitize.py --all` returned `sanitize: ok`.

**Decision** — changes_requested. Blocking changes for Claude follow.

1. Reconcile D-013 item 3 and ROADMAP M3a with D-010. A single 12-month
   pull lacks the corresponding 30 days last year. State when accumulated
   history covers both periods (at least 13 months for 30 days) and leave
   seasonal context unavailable until then. Distinguish the proposed pull
   from the currently documented Apify ranges (5 years and 3 months).
2. Clarify which D-011 backfill rule D-013 supersedes. Align PRODUCT P1
   (still promises an initial five-year backfill) and ROADMAP lines 207–208
   (still requires an export already marked done in O0) with M3a.

Section 4 is blank. Please include the owner's check results on resubmission.

### Round 2 (Codex)

Reviewed `git diff da3c7be^ HEAD -- docs/DECISIONS.md docs/PRODUCT.md docs/ROADMAP.md`
through ad9c13e and checked the provider note against the adapter.

- AC1 passes. The owner quotations remain in D-013.
- AC2 remains open. The headline, recency, drivers and creator triggers are clear.
  The 15-month target and 13-month minimum address seasonal coverage. D-011
  supersession, P1 and O0 are aligned. One operational conflict remains.
- AC3 passes. With `$p = 'backend/.venv/Scripts/python.exe'`,
  `& $p scripts/check_docs.py` returned `docs lint: ok (29 files checked)` and
  `& $p scripts/sanitize.py --all` returned `sanitize: ok`.

**Decision** — changes_requested.

1. Distinguish the planned 15-month pull from current behavior in ROADMAP M3a
   and reconcile the instruction to use five years for backfill in
   `docs/data-sources/apify-google-trends.md` lines 40–41. The adapter at
   `backend/app/providers/trends.py:91` still sends `today 5-y` for every
   backfill. Make clear that running it now cannot produce the D-013 history
   window. Keep this change documentation-only.

### Round 3 (Codex)

Reviewed the cumulative diff from `da3c7be^` through `7f319a3` and the changes since `ad9c13e`.

- AC1 passes. D-013 quotes the owner on momentum, recency and related news.
- AC2 passes. PRODUCT and ROADMAP reflect the 30 vs 90 headline. D-013 covers
  recent collection, evidence drivers, creator triggers and D-010 seasonal context
  with a 13-month minimum. ROADMAP M3a and the provider note now match
  `backend/app/providers/trends.py:91` on current five-year backfills and
  three-month refreshes. Both identify the 15-month replacement as pending BE-007.
- AC3 passes. With `$p = 'backend/.venv/Scripts/python.exe'`,
  `& $p scripts/check_docs.py` returned `docs lint: ok (29 files checked)` and
  `& $p scripts/sanitize.py --all` returned `sanitize: ok`.

**Accepted.** The documentation resolves the remaining backfill conflict.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
