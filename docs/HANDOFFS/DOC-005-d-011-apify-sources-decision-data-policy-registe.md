# DOC-005: D-011 Apify sources: decision, data policy register, four source notes, M3 rework, owner actions

Task card: [docs/AGENT_QUEUE/DOC-005.md](../AGENT_QUEUE/DOC-005.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** the owner chose Apify for Instagram, TikTok, Reddit,
  and Google Trends (D-011), after the terms-of-service risk was explained.
- **Scope (included):**
  - D-011 in DECISIONS.
  - The DATA_POLICY §1 rule 3 note and the §3 register.
  - Four source notes: `apify-google-trends`, `apify-instagram`, `apify-tiktok`, and
    `apify-reddit`. Their facts come from the Apify Store pages, researched
    2026-12-15; conflicting prices are flagged.
  - The ROADMAP M3 rework (M3a framework plus Trends; M3b social), the owner actions,
    and the cost estimate.
  - PRODUCT P1 and P2, and `.env.example` (`APIFY_MONTHLY_BUDGET_USD`).
- **Acceptance criteria.** *Codex judges the technical handling:*
  1. The note-to-schema mappings are implementable against DATABASE.md v3: the metrics,
     signal families, and quality mapping (`hasData`, `isPartial`, −1 → unknown).
  2. The data minimization (no author fields, caption excerpts only, 90-day retention)
     is implementable, and any schema gaps are named, for example an excerpt-retention
     timestamp.
  3. The M3a/M3b split is buildable with labelled fixtures before a token exists. The
     budget guard is well-defined.
  4. `check_docs.py` passes.
- **Branch/worktree expectations:** `claude/D-011-apify-sources`.
- **Approval gates and open questions for the user:** the plan and spend limit (O6).
  Note: the owner added an Apify *connector* to Claude on the web. That is a Claude
  tool for exploring and testing Actors; the product itself uses `APIFY_API_TOKEN`.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: documentation of an owner decision.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** done as scoped. Analysis of the owner's 5-year exports, Dec 2026 vs Nov 2026
  and vs Dec 2025, with the partial current month flagged:
  - **Saint Laurent:** "saint laurent paris" is about 0, and "ysl" dominates. All aliases
    combined: month-over-month +23%, **year-over-year +1%**. The Sep–Dec climb mirrors
    2025, so it is mostly seasonal.
  - **Dior jeans:** month-over-month −10%, but **year-over-year +28%**, and Sep–Dec runs
    28–75% above the year before, which is a sustained trend.
- **Docs updated:** DECISIONS, DATA_POLICY, data-sources (4 new notes and the index),
  ROADMAP, PRODUCT, and `.env.example`. `check_docs.py`: ok (28 files).

### Addendum before review (Claude, 2026-12-15)

M3a design decisions were added to ROADMAP:

- the entity series is the alias sum within a comparison group;
- spend safety: `APIFY_LIVE` defaults to false, the scheduler is off by default, the
  budget defaults to $1, and monitoring is limited to the slice entities;
- the 5-year backfill comes from Apify, with `trends_csv` disabled until approved;
- Dior Jeans becomes a garment entity under Dior.

These feed the BE-003 brief. `check_docs.py`: ok.

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
