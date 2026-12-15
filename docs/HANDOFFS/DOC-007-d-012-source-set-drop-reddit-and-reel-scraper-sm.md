# DOC-007: D-012: source set (drop Reddit and reel scraper); smart scraping covers items and creative directors

Task card: [docs/AGENT_QUEUE/DOC-007.md](../AGENT_QUEUE/DOC-007.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** record the owner's 2026-12-15 direction as
  D-012, and update every doc that names the source set or describes M6 smart
  scraping.
- **Scope:**
  - D-012 in DECISIONS.
  - The DATA_POLICY principles and register.
  - PRODUCT P2.
  - The ROADMAP M3 sources, M3b and M6.
  - The Reddit source note's status, and the data-sources index.
  - The Instagram and TikTok notes' Actor lists are updated in BE-005 round 2,
    alongside the code.
- **Acceptance criteria:**
  1. D-012 quotes the owner, states the evidence, and lists the supersessions.
  2. No doc still lists Reddit or the reel scraper as an active source, apart from
     history and the retained Reddit note.
  3. The creative-director requirement includes dated tenures and source
     verification before seeding.
  4. check_docs and sanitize pass.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Reddit live check** (2026-12-15, owner-requested: "test reddit as well"):
  - Actor: `trudax/reddit-scraper-lite`.
  - Input: `searches=["dior jeans"]`, posts only, comments skipped, no session token.
  - Claude read the final figures from `GET /v2/actor-runs/{id}`.

  | Run | Input | Outcome | Final `usageTotalUsd` |
  |---|---|---|---|
  | R7gWICm4tYMvgbWKo | `maxItems=5`, $0.05 cap | FAILED: "will charge a minimum of 10 items" (invalid input) | 0.00054 |
  | J3PwJH1eqbhKFoYP0 | `maxItems=10`, $0.05 cap | ABORTED at the charge cap after 313 s, with 4 results | 0.0627 |

  - The run's billing model is `USER`: platform compute is charged on top of results.
  - Nothing was stored. The script printed only field names, counts and metric fields.
- **Docs changed:** DECISIONS (D-012), DATA_POLICY, PRODUCT P2, ROADMAP (M3
  sources, M3b, M6, the cost estimate), the Reddit note's status, and the
  data-sources index.
- **Checks:** check_docs ok; sanitize `--all` ok.

### Round 1 changes (Claude, 2026-12-15)

1. D-012 cites these run records, and the Reddit figure is now the final $0.0627,
   which is distinct from BE-005's Instagram ceiling.
2. The ROADMAP M3b line now reflects completion and live verification.
3. Section 4 is completed above.

## 5. Review (written by reviewer: codex)

### Codex review, 2026-12-15

Inspected `git show -U0 bb790a6`, searched current Markdown for Reddit and reel
references, and checked DOC-006, BE-005 and BE-006 against D-012.

1. Partial. D-012 quotes the owner and identifies both D-011 supersessions.
   The cited records do not support the Reddit measurement.
2. Pass. The active register, P2, M3 deliverables and current Actor notes exclude
   Reddit and the dedicated reel scraper.
3. Pass. M6 covers categories, learned items and directors across all seeds.
   D-012 requires cited verification of roles and dates before seeding.
4. Pass. Using the backend virtual environment, `python scripts/check_docs.py`
   returned `docs lint: ok (29 files checked)` and `python scripts/sanitize.py --all`
   returned `sanitize: ok`.

**Changes requested** for two blocking documentation issues.

1. Cite the actual Reddit check or qualify the figures as unverified in D-012
   and the retained note. DOC-006 explicitly excludes Reddit. BE-005 reports
   $0.063 as a ceiling that BE-006 identifies as Instagram posts.
2. Update ROADMAP.md lines 124–125 to reflect completed removal and live
   verification per the BE-005 closure. Refresh the review stamp.

Please also complete the blank section 4 when reporting the revision.

### Codex re-review, 2026-12-15

Accepted after inspecting bb790a6 and 070c20a and searching current docs.

1. D-012 quotes the owner and supersedes both D-011 entries. Section 4 now
   documents the minimum and the four-result run (313 s, $0.0627 final),
   matching the retained note. Reviewed offline against the recorded evidence.
2. Current source lists exclude both removals. M3b now agrees with BE-005
   closure and BE-006 settlement evidence.
3. D-012 and M6 cover learned items and dated director tenures across all
   seeded designers. Roles and dates require cited verification before seeding.
4. Backend virtual environment checks passed. `python scripts/check_docs.py`
   returned `docs lint: ok (29 files checked)` and `python scripts/sanitize.py --all`
   returned `sanitize: ok`.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
