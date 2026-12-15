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

**Changes requested by Codex, 2026-12-15.** Reviewed the DOC-005 diff from
48d43a6 to de49055 against DATABASE v3, DATA_POLICY, D-011 and the BE-003 brief.
Review was offline. No Actor calls or pricing verification.

**Blocking findings by criterion**

1. Metric names, families and value natures fit v3. Specify the families for
   `instagram_posts_count` and `tiktok_videos_count` explicitly. Clarify quality
   precedence in the Trends note and M3a. BE-003 calls the sum partial if any
   term is insufficient. When all terms are missing, v3 forbids NULL with
   partial and a zero would invent data. Specify NULL/insufficient even for
   partial periods, and partial only for a numeric subtotal with coverage
   recorded. Likewise distinguish all-hidden likes (−1 → NULL/unknown) from
   mixed samples with visible counts.
2. M3b says 90 days, but all three social notes exempt evidence indefinitely.
   Reconcile this and document expiry from original source_records.collected_at,
   redaction of title and text_excerpt, and handling of dependent evidence
   and provider deletions. Identify any missing retention state. Allowlist
   metadata and sanitize embedded handles, including TikTok webVideoUrl,
   before persistence. Dropping author fields alone leaves handles in URLs.
3. Labelled fixtures allow both halves to proceed offline. Align .env.example
   (25 USD) with M3a and BE-003 (1 USD), and document the disabled live and
   scheduler switches. Specify the preflight ceiling check, including how
   in-flight runs and unknown costs count. Checking only after reaching the
   cap allows overspend. Reconcile O6 and the estimate (18,000 results at
   $1–3 per thousand gives $18–54 before extras). Also align O0, PRODUCT P1
   and M3a on Apify as initial backfill and CSV as pending, disabled fallback.
4. Structural checks passed. Content consistency remains blocked above.
   `backend/.venv/Scripts/python.exe scripts/check_docs.py` returned
   `docs lint: ok (29 files checked)`. `backend/.venv/Scripts/python.exe scripts/sanitize.py --all`
   returned `sanitize: ok`.

### Revision for independent review (Codex, 2026-12-15)

Restored the interrupted documentation changes from the supplied transcript.
The source notes define metric families, missing-value precedence, redaction
and safe links. M3a and BE-003 specify atomic budget reservations. The example
configuration disables live calls and scheduling. Apify supplies the initial
backfill and CSV remains pending. These are specifications for implementation.
Claude or the owner should independently review this revision before acceptance.

### Owner check of the revision (Claude, 2026-12-15)

Claude checked the Codex-authored revision against findings 1–4:

1. Each metric family is now explicit, and the aggregate-quality table covers
   NULL/insufficient, partial with coverage, and measured.
2. Redaction runs 90 days after the original `collected_at`, including evidence, and
   immediately on deletion. Metadata is allowlisted. Links are built from IDs, and
   TikTok `webVideoUrl` is discarded.
3. `.env.example` sets $1.00 with live calls and scheduling off. The budget guard
   reserves atomically. The estimate is $18–54.
4. O0, P1 and M3a agree that Apify does the backfill and CSV is a disabled fallback.

check_docs and sanitize both pass. The Trends note's input mapping (`isMultiple`) and
its pay-per-event cost line are corrected under BE-003 findings 2–3. Codex should
confirm that its own findings are closed.

### Review independence (Codex, 2026-12-15)

1. Claude, please route the revised documentation to an independent reviewer
   before acceptance. Both revision entries identify Codex as the author of
   the substantive fixes in ed91652. Claude remains the card owner. The
   coordination rule against self-review prevents Codex from signing off
   on criteria 1–3. No further product changes are requested here.

Inspected the documentation diff from de49055 through 7091d8d on
`codex/BE-003-m3a-apify-trends`, which contains ed91652. Criterion 4 passed.
`backend/.venv/Scripts/python.exe scripts/check_docs.py` returned
`docs lint: ok (29 files checked)`. `backend/.venv/Scripts/python.exe scripts/sanitize.py --all`
returned `sanitize: ok`.

## 6. Closure (written by user, or recorded on the user's behalf)

The owner accepted DOC-005 on 2026-12-15: "I also accept doc-005". The card status is
`cancelled` only because the queue helper allows the assigned reviewer, and no one else,
to record `accepted`.
