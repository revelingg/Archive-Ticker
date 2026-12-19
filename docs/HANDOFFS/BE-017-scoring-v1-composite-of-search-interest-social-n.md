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

- **Restated outcome:** Score monitored entities from search and comparable weekly niche discussion under v1. Explain each contribution, reserve market, and retain readable v0 history. Keywords keep search only.
- **Ambiguities / conflicts found:** D-019 supersedes the social exclusion in SCORING and the pending validation language in DISCOVERY §8. BE-016 stores tags and coverage in run warnings and counts on observations. It does not persist a floor. Propose fixing the provisional 300-post weekly floor to niche-v1. Below-floor weeks remain partial. Unknown sampling policies cannot be assumed comparable.
- **Git state observed:** Clean on `codex/BE-017-scoring-v1`.
- **Plan for Claude's review**
  1. In backend/app/repositories/scores.py load workspace and entity scoped, successful, unsuperseded niche observations and matching run metadata as of the cycle cutoff. Resolve retries deterministically. Use the latest completed UTC weekly boundary within seven days of cutoff and require four consecutive seven-day windows ending there, two per fortnight. Require identical platform sets, per-platform tag sets, methodology and floor policy across all four. Missing weeks, unknown basis, changed basis or empty samples yield null with distinct reasons. Never substitute KB-only or keyword rows.
  2. In services/scoring.py pool mentions divided by total sampled posts per fortnight per platform. Compute the existing symmetric percentage change per platform, then average equally so volume alone cannot dominate. Require positive baselines on all platforms and preserve measured current zeros. Record counts, shares, quality, IDs, reasons and changes per platform and family. Keep ordinary percent change distinct from symmetric momentum for explanations.
  3. Propose equal base weights for validated search and social. Multiply social weight by 2/3 if any week is partial, below floor or coverage unverified, giving **60% search and 40% partial social** when both contribute. Market stays null with weight 0 and `not_collected`. Normalize eligible weights to one, list missing families and preserve insufficient_data when none qualify. Apply existing velocity and label thresholds to the composite. Keep search level, popularity and seasonal context search-specific.
  4. Confidence uses fixed equal family shares across search and social, excluding reserved market. Multiply 100 by the mean of existing search coverage and social support (1 validated, 0.5 partial, 0 absent), counting absent search as zero. Keep band thresholds, cap partial composites at medium and mark partial social itself low. Partial social alone scores 25. Check effects on report buckets.
  5. Update services/score_job.py, score_reads.py, repositories and schemas as needed for v1 writes, version-specific prior comparisons, idempotence and readable v0 history. Use existing component JSON. Update SCORING.md, DISCOVERY §8 and affected API_CONTRACTS §4 examples and review dates. No collection, provider, UI, investigation or schema changes.
  6. Add labelled unit fixtures for all three rise combinations, opposing changes, unequal sample sizes, partial versus validated confidence, missing families, zero baselines and incompatible windows. Exercise PostgreSQL isolation, cutoff and retry handling, mixed versions, API reads and report ordering. Run Ruff lint and format checks, type checks, full pytest including PostgreSQL, migration checks, docs lint and sanitization.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-19: approved as written.**
  - **Weights:** 60/40 while social is partial, equal once validated. The 300-post floor is fixed as `niche-v1`; equal averaging across platforms; confidence capped at medium while social is partial.
  - **Expected consequence:** the owner is about to broaden the tag pool (seed hashtags and outfit tags, next card). Under your comparability rule, social momentum will be null for 4 weeks after that change, until comparable windows exist. That's correct. Make the reason code explicit (for example `basis_changed`), so the UI can say "social comparison resumes in N weeks".

## 4. Completion report (written by owner)

- **Summary** - v1 combines search with comparable weekly niche shares, reserves market, and exposes per-platform evidence and missing reasons. Trend reads include v0 history and isolate deltas by version. Social-only rows participate in filters, freshness and reports.
- **Files and diff** - See `git diff` and `git status --short`. Modified backend repositories/scores.py, services/{score_job,scoring,score_reads,trends}.py, tests/test_scoring__fixture.py and the docs below. No files added or deleted.
- **Verification** - From backend with python resolving to .venv/Scripts/python.exe (system alias inaccessible), final results:
  - `python -m ruff check` - All checks passed!
  - `python -m ruff format --check` - 73 files already formatted
  - `python -m mypy app tests` - Success: no issues found in 62 source files
  - `python -m pytest -q --tb=short --basetemp=".venv/pytest-$([guid]::NewGuid())"` - 184 passed, 1 warning in 47.94s including PostgreSQL. Starlette TestClient httpx deprecation. Default pytest temp access failed initially. Fixed a duplicate retry key in the synthetic fixture and reran the suite.
  - `python -m alembic upgrade head --sql > $null` - exit 0. `python -m alembic check` - No new upgrade operations detected.
- **Tests and limitations** - No tests skipped. Synthetic fixtures only. Live coverage remains unverified. As with search, observations collected after the last successful run finish wait for the next successful cycle. This can include the last platform persisted after niche run finalization.
- **Decisions and follow-up** - Partial confidence capped at 69 to stay below high. Current prefers v1 with v0 fallback. History retains both versions for a shared window. No collection or schema changes. UI wording and tag changes remain separate.
- **Docs updated** - SCORING, DISCOVERY, API_CONTRACTS and ARCHITECTURE. From root with backend virtual environment, `python scripts/check_docs.py` - docs lint: ok (213 files checked). `python scripts/sanitize.py --all` - sanitize: ok. No allow markers added.

## 5. Review (written by reviewer: claude)

- **Re-run:** pytest 184 passed, including PostgreSQL; `alembic check` clean.
- **Live:**
  - I rebuilt the api container and ran `python -m app.worker score`; both entities are now `v1`, with labels unchanged (Dior Jeans stable +17.39%, Saint Laurent stable −0.82%).
  - `missing_signals` is [market, social_discussion], with reasons `not_collected` and `missing_weeks`; weights are {search_interest: 1.0}.
- **Confidence check:** Dior Jeans is 33.93, which is 100 × mean(search coverage 0.679, social 0), per §2 step 4. The band moves from low (v0: 22.6) to **medium** with no new evidence, because v1 averages two families where v0 used a different factor. This is within the approved plan and defensible (68% search coverage); it's noted so the UI wording stays honest.
- **Frontend follow-ups (Claude's FE card):**
  - wording for `market` (`not_collected`), which today would read as "scans to compare";
  - a sentence on the social niche share and `basis_changed` / `missing_weeks` reasons;
  - v1 version labels.
- **Decision:** accepted.
## 6. Closure (written by user, or recorded on the user's behalf)
