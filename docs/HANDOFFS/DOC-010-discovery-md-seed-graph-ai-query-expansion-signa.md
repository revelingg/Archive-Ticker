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

- **Docs:** the new `docs/DISCOVERY.md`, the docs index, and the ROADMAP M6 link.
- **Checks:** check_docs ok; sanitize `--all` ok.

### Round 1 changes (Claude, 2026-12-15)

1. TikTok rates and the 41 vs 8 result are labelled as sample estimates. Growth now
   requires comparable coverage. The 41 vs 8 sample reached back to October 19.
2. The extraction vocabulary is separated from executable queries. The first cycle
   uses seeds only. Category queries begin only after evidence surfaces a category,
   and tracking needs review.
3. The Instagram keyword mode is named: the approved hashtag scraper with
   `keywordSearch`. The doc states the privacy rules: no authors, sanitized excerpts,
   AI clearance pending. The Instagram note's hashtag-growth claim is flagged as an
   M6 follow-up.

## 5. Review (written by reviewer: codex)

### Round 1, 2026-12-15 — changes_requested

Inspected commit `f54b83d`, including the index and M6 links, against D-011 through
D-014, DATA_POLICY and both social source notes. Pilot data was unavailable for replay.

- Criterion 1 needs revision below. Hashtag totals are marked unusable and no author
  fields are requested.
- Criterion 2 passes. The design is explicitly proposed for M4/M6.
- Criterion 3 passes. Costs are approximate and the owner decides budgets and thresholds.
- Criterion 4 passes. `backend/.venv/Scripts/python.exe scripts/check_docs.py` returned
  `docs lint: ok (30 files checked)`. `backend/.venv/Scripts/python.exe scripts/sanitize.py --all`
  returned `sanitize: ok`.

Blocking documentation changes for Claude

1. In §§4–5 and 7, label TikTok rates and the 41 versus 8 result as sample estimates.
   The TikTok source note classifies counts as sampled. Sorting the newest N results
   cannot establish complete coverage. Require comparable coverage before claiming
   growth, especially if the result cap cuts off the older window.
2. In §§2–3, distinguish the fixed extraction vocabulary from executable queries.
   D-014 starts with seeds only. Make clear that evidence must surface a category
   before name × category searches begin and that tracking requires review.
3. In §§3–4, identify the Instagram keyword mode and Actor or mark the mapping pending.
   D-012 excludes the dedicated reel scraper. State that post authors are excluded,
   only sanitized excerpts are retained, and sending source text to AI remains
   subject to provider clearance. The Instagram note still calls hashtag growth a
   strong signal. Flag that conflict explicitly for follow-up within the proposal.

Non-blocking — Section 4 is blank. Record the check results on resubmission and
clarify why the age analysis covers 62 of the 63 reels in the brief.

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

### Round 2, 2026-12-15 — accepted

Reviewed `git diff ba103dd HEAD -- docs/DISCOVERY.md docs/README.md docs/ROADMAP.md`
through f7deaf2. Both links are current. All three blocking findings are resolved.

1. Pass. The proposal follows D-011 through D-014 and DATA_POLICY. It limits the
   first cycle to seeds, requires evidence for category queries and review for
   tracking, and qualifies TikTok estimates by window coverage. Instagram uses
   the hashtag Actor. Totals are unusable and the source note follow-up is explicit.
   Authors are excluded, excerpts sanitized and AI clearance still pending.
2. Pass. The status identifies a proposal for M4/M6.
3. Pass. Tier costs are estimates. The owner retains budget and threshold decisions.
4. Pass. `backend/.venv/Scripts/python.exe scripts/check_docs.py` returned
   `docs lint: ok (30 files checked)`. `backend/.venv/Scripts/python.exe scripts/sanitize.py --all`
   returned `sanitize: ok`.

Non-blocking. The age analysis still covers 62 of 63 reels without explaining
the exclusion. Pilot records were unavailable for independent verification.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15. The non-blocking note is resolved: 1 of the 63 reels had no timestamp.
