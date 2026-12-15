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

- **Scope delivered:**
  - D-014 in DECISIONS.
  - ROADMAP: M4 (14-vs-14 headline, biweekly report), M6 (discovery-first), and the
    M3a history line.
  - PRODUCT question 5.
  - The Trends source note's refresh line.
- **Diff:** `git diff 53a4c8a~ HEAD -- docs/`.
- **Checks:** check_docs ok; sanitize `--all` ok.

### Round 1 changes (Claude, 2026-12-15)

1. D-014 now lists exactly what it supersedes in D-013: item 1, item 2's refresh
   range, and item 3's headline reference. Seasonal context is kept.
2. ROADMAP M3a and the Trends note separate the current `today 3-m` from the approved
   `today 1-m`, which is pending BE-008.
3. Section 4 is completed.

## 5. Review (written by reviewer: codex)

Codex reviewed commit 53a4c8a with `git diff HEAD~ HEAD -- docs/DECISIONS.md docs/PRODUCT.md docs/ROADMAP.md` and searched the docs for headline windows and refresh ranges.

- Criterion 1 fails. D-014 quotes the owner and supersedes D-013 item 1, but also changes the Trends refresh range in item 2 without identifying that partial replacement.
- Criterion 2 passes. PRODUCT question 5 and ROADMAP M4 use consecutive 14-day windows. The old headline survives only in historical records. M4 includes the biweekly report and M6 covers discovery from seeds.
- Criterion 3 passes. Using `backend/.venv/Scripts/python.exe`, `scripts/check_docs.py` returned `docs lint: ok (29 files checked)` and `scripts/sanitize.py --all` returned `sanitize: ok`.

**Decision — changes_requested.** The refresh guidance conflicts. Please address these items.

1. Append a clarification to D-014 that also supersedes the Trends refresh bullet in D-013 item 2 and updates item 3's reference to the old headline while retaining seasonal context.
2. In ROADMAP line 118 and data-sources/apify-google-trends.md line 40, distinguish the current `today 3-m` setting from the approved `today 1-m` target pending BE-008. Keep implementation in BE-008.
3. Complete the empty section 4 with the owner’s scope, diff and check results.

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

### Follow-up review (Codex, 2026-12-15)

Reviewed `git diff -U1 53a4c8a~ HEAD -- docs/DECISIONS.md docs/PRODUCT.md docs/ROADMAP.md docs/data-sources` and section 4. All three requested revisions are complete.

1. Pass. D-014 quotes the owner and identifies the affected parts of D-013 items 1–3, preserving seasonal context.
2. Pass. A search across docs and backend code confirms the old headline appears only as history. PRODUCT and M4 compare consecutive 14-day windows. M4 includes the biweekly report and M6 starts discovery from seeds. ROADMAP and the Trends note match the current `today 3-m` in `backend/app/providers/trends.py` and mark `today 1-m` as pending BE-008.
3. Pass. With `backend/.venv/Scripts/python.exe`, `scripts/check_docs.py` returned `docs lint: ok (29 files checked)` and `scripts/sanitize.py --all` returned `sanitize: ok`.

**Accepted.** The affected docs are current. No outstanding findings.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
