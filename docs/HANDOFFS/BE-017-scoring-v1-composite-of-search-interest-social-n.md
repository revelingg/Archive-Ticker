# BE-017: Scoring v1: composite of search interest + social niche share (market slot reserved) (D-019)

Task card: [docs/AGENT_QUEUE/BE-017.md](../AGENT_QUEUE/BE-017.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome (D-019):** a trend's score combines **search interest** (Google Trends, as today) with **social discussion**, measured as the entity's niche share from BE-016 (`social_discussion` `niche_share` observations). A **market** slot is reserved (null with reason `not_collected`) until marketplace collection exists. This supersedes SCORING.md's rule that social components stay null.
- **Rules to design in §2 and document in SCORING.md:**
  1. **Social momentum:**
     - The niche share in the current 14 days against the previous 14 (D-014), aggregating the weekly niche windows (two plus two).
     - The comparison only uses windows whose sample basis (platforms, tag set, sample floor) is comparable; otherwise null with a reason code.
     - Per platform first, then combined.
  2. **Confidence:**
     - A `partial` share (below the floor, or coverage unproven, which is every share today) lowers the social component's confidence and weight. It never hides the share or turns it to zero.
     - The overall confidence band reflects which families contributed.
  3. **Composite:**
     - Weighted momentum across the available families, with proposed starting weights (for example search 0.6, social 0.4 while social is partial).
     - Renormalised over the families present, with the missing families listed in `missing_signals` and reasons in components.
     - Labels (rising, cooling and so on) use the composite.
     - `score_version` is bumped to `v1`; history stays comparable by version.
  4. **Explanations:** components record each family's change, weight, sample size, quality and reason codes, so the UI can write "social talk is up X% in the archive niche" (the frontend change is a separate card).
  5. **Market:** the slot exists with weight 0 and the reason `not_collected`, so adding it later is a weight change, not a schema change.
- **Exclusions:** marketplace collection; the frontend; the tag pool and rotation (separate card); the investigation trigger.
- **Acceptance:**
  1. Fixtures where search is flat and social rises, search rises and social is flat, and both rise give sensible composite labels.
  2. Partial social lowers confidence without zeroing.
  3. A missing family renormalises, with a reason.
  4. Incomparable windows give a null social component with a reason.
  5. v0 history stays readable, and v1 is labelled.
  6. pytest (including PostgreSQL) passes.
  7. SCORING.md is rewritten for v1, and API_CONTRACTS §4 is updated if fields change.
- **Approval gates:** the starting weights are proposed in §2 for Claude's review; no owner gate.

## 2. Acknowledgement and plan (written by owner: codex)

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

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
