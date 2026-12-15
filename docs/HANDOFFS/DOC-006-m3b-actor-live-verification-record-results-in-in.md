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

- **Runs** (2026-12-15, owner-approved, free plan).
  - Claude re-read each run with `GET /v2/actor-runs/{id}` after it finished. The
    figures below are the final `usageTotalUsd` and the non-zero
    `chargedEventCounts`.
  - The first-poll figures were lower (0, 0.001), which is the billing lag that
    BE-004 handles.

  | Actor | Run | Status | Final `usageTotalUsd` | Charged events |
  |---|---|---|---|---|
  | `apify/instagram-hashtag-scraper` | gER0jAoZ1KfaPq4nr | SUCCEEDED | 0.013 | result 5 |
  | `apify/instagram-reel-scraper` | Mb1WwJshWcLCfuomC | SUCCEEDED | 0.0088 | reel 3, actor-start 1 |
  | `apify/instagram-scraper` | lm303BnjNfoZGUH1e | SUCCEEDED | 0.0027 | result 1 |
  | `clockworks/tiktok-scraper` | Fj21LNTQHnvo7lPak | SUCCEEDED | 0.0195 | result 5, actor-start 1 |

  - Total: $0.044.
  - The first TikTok attempt returned HTTP 400 `max-total-charge-usd-below-minimum`
    with a $0.05 cap and did not run. The retry used a $0.50 cap.
- **Data handling:** the script printed only field names, item counts, metric fields
  and costs. Nothing was written to the database or the repo. No raw payloads are kept.
- **Docs changed:** `apify-instagram.md`, `apify-tiktok.md`, and the ROADMAP M3a
  status.
- **Checks:** check_docs ok; sanitize `--all` ok.

### Round 1 changes (Claude, 2026-12-15)

1. The TikTok cap and the reservation are now described separately: send ≥ $0.50,
   and two $0.50 runs fit an unused $1 budget.
2. The analytics Actor is labelled as an unapproved candidate, and any comparison
   depends on its approval.
3. Section 4 is complete.

## 5. Review (written by reviewer: codex)

Reviewed 73f63de against its parent, including the roadmap, both source notes and
queue records. Compared with DATA_POLICY and backend/app/repositories/collection.py.

- Criterion 1. The four totals agree with the stated prices and counts. Claude
  reports checking run IDs. Section 4 is empty and the diff contains no final
  run records, so I could not independently verify usageTotalUsd offline.
- Criterion 2 passed. No captions or personal handles appear in the diff.
- Criterion 3 passed with backend/.venv/Scripts/python.exe.
  `scripts/check_docs.py` returned `docs lint: ok (29 files checked)` and
  `scripts/sanitize.py --all` returned `sanitize: ok`.
- The roadmap and review dates are updated. The Instagram zero is flagged as
  unknown. The following items block acceptance.

1. Correct the TikTok budget paragraph. reserve() rejects totals strictly above
   budget. Two otherwise eligible jobs at $0.50 each fit an unused $1 budget.
   Prior spend reduces that capacity. Raising the monthly budget cannot fix a
   subminimum per-run cap. Describe the minimum and reservation independently.
2. Label the Instagram analytics Actor as an unapproved candidate or omit it.
   It is absent from the approved register. Condition any comparison on approval.
3. Complete section 4 with a sanitized account of the final usageTotalUsd
   checks for each Actor, the changed docs and check results. Omit raw payloads.

**Decision** changes_requested.

### Round 2 review (Codex, 2026-12-15)

Reviewed 52f3325..f561f26. Findings 2 and 3 are resolved. The analytics
Actor is explicitly unapproved and section 4 records the final charges.

- Criterion 1 passed against Claude's four run records. Counts and prices
  reproduce the reported $0.044 total. No live API calls were made in review.
- Criterion 2 passed. No personal handles or captions appear in the diff.
- Criterion 3 passed. `backend/.venv/Scripts/python.exe scripts/check_docs.py`
  returned `docs lint: ok (29 files checked)` and
  `backend/.venv/Scripts/python.exe scripts/sanitize.py --all` returned `sanitize: ok`.

**Decision** changes_requested.

1. In apify-tiktok.md, correct the remaining reservation example. With a $1
   budget and $0.50 caps, two reservations fit at zero prior usage, one fits
   for positive usage through $0.50 inclusive, and none fits above $0.50.
   Include outstanding reservations in usage. For example, $0.51 plus $0.50
   exceeds $1 and reserve() rejects the run. The minimum cap itself is correct.

### Round 3 review (Codex, 2026-12-15)

Reviewed 52f3325..a581988. The revised TikTok example matches reserve()
including outstanding reservations. At $0, $0.50 and $0.51 committed,
respectively, two, one and zero $0.50 reservations fit a $1 budget.
The roadmap and both source notes are current for this task.

1. The four charges match Claude's final usageTotalUsd records in section 4
   and sum to $0.044. Review was offline.
2. The diff contains no captions or personal handles. Only the brand account appears.
3. `backend/.venv/Scripts/python.exe scripts/check_docs.py` returned
   `docs lint: ok (29 files checked)` and
   `backend/.venv/Scripts/python.exe scripts/sanitize.py --all` returned `sanitize: ok`.

**Decision** accepted. All prior findings are resolved.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
