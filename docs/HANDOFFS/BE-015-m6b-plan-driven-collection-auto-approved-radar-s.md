# BE-015: M6b: plan-driven collection: auto-approved radar searches feed the worker, with query retirement (D-018)

Task card: [docs/AGENT_QUEUE/BE-015.md](../AGENT_QUEUE/BE-015.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome (D-018):** the searches the planner proposes are what the engine collects. Radar-tier proposals are approved automatically and run on the schedule within the Apify and OpenAI budget guards; there's no per-search approval. This closes the verified gaps 1 to 3 in ARCHITECTURE §11.
- **Background:**
  - BE-012 stores proposals as `proposed`.
  - `worker.collection_cycle` collects a fixed `SOURCES` list for every monitored seed and never reads `search_plans`.
  - D-014 limits the first cycle to brand, aliases and creative directors; other families stay evidence-gated (`requires_evidence`).
- **Scope:**
  1. **Auto-approval.** Radar-tier proposals without `requires_evidence` are saved as `approved` (record that it was automatic, with the policy version). Evidence-gated proposals stay `proposed` and are never collected in this task. Manual reject and retire via the existing PATCH still works.
  2. **Plan-driven collection.**
     - `collection_cycle` reads each monitored seed's approved radar queries and maps them to the approved sources: Google Trends terms (at most 5 per run, per DISCOVERY §6) and the social hashtag or keyword inputs the existing providers accept.
     - Each observation's link to its plan query is kept, as provenance.
     - Fall back to today's behaviour (the seed name and aliases) only when a seed has no approved plan, so collection never silently stops.
  3. **Retirement:** a query that returns no observations in N consecutive successful cycles (N configurable, default 3) is marked `retired` with a reason. Failed runs don't count toward retirement.
  4. **Budget:** reuse the existing Apify budget guard; a cycle stops cleanly at the cap, and there's no launch on page load. No live OpenAI or Apify runs in this task: use fixtures and fakes.
- **Exclusions:**
  - focus and deep-dive tiers (they need evidence);
  - candidate extraction and the review UI (M6c);
  - the niche trigger (experimental, DISCOVERY §8);
  - any frontend change;
  - any live paid run.
- **Acceptance:**
  1. A planned radar query is auto-approved; an evidence-gated one isn't.
  2. A cycle collects exactly the approved queries per seed, within the per-run term limit, with plan provenance on the observations.
  3. A seed with no plan uses the fallback.
  4. Retirement after N empty successful cycles; failures don't count.
  5. The budget cap stops a cycle mid-way without partial corruption.
  6. pytest (including PostgreSQL) and `alembic check` pass; any migration is reviewed.
  7. DISCOVERY, ARCHITECTURE §11, API_CONTRACTS (if fields change) and DATABASE are updated.
- **Approval gates:** none, beyond Claude's plan review. Live runs wait for owner actions: OpenAI credits, and the Apify Starter plan with `APIFY_MONTHLY_BUDGET_USD` set.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Automatically approve eligible radar proposals and collect them on schedule with query provenance, budget limits, seed fallback and retirement after repeated empty successes. Offline verification only.
- **Ambiguities / conflicts found:** DISCOVERY §6 says radar uses Trends only. Please confirm the brief's explicit inclusion of existing approved social inputs for M6b. I propose retaining fallback when no eligible approval exists while excluding terms explicitly rejected, retired or evidence-gated, even if also aliases. If all fallback terms are excluded, report the skip. Apply automatic approval on new saves only, preserving historical decisions.
- **Git state observed (branch, `git status` summary):** Clean on `codex/BE-015-m6b-plan-collection`.
- **Plan (files, steps, tests, risks):**
  1. Update backend/app services and repositories for plans, models/plans.py and a new Alembic revision. Persist automatic approval and policy version, empty streak and retirement reason. Keep PATCH decisions effective and filter by workspace, seed, approved status, radar tier and evidence flag independently. Test isolation, manual overrides and repeated proposals.
  2. In worker.py, collection repositories/services and existing provider input builders, resolve deterministic per-seed terms, deduplicate equivalent inputs, batch Trends at five and map social inputs per approved scope. Preserve term attribution through normalization and reconciliation with durable run-to-query and observation-to-query links. Test multi-batch attribution, fallback, collisions and retries without modifying historical observations.
  3. Reuse the existing launch guard and stop further launches on budget refusal. Preserve completed writes. Count once per query per fully successful cycle, reset on observations, leave failures, pending runs and interrupted cycles out of the empty count. Retire atomically at a positive configurable threshold (default 3). Test mixed outcomes, replay, cap interruption and concurrent manual decisions with fakes and PostgreSQL.
  4. Update DISCOVERY, ARCHITECTURE §11, DATABASE and API_CONTRACTS for affected behavior, plus configuration docs. Run Ruff lint/format, type check, pytest including PostgreSQL, migration checks including alembic check, docs lint and sanitization. No live calls, provider changes, frontend changes or new tiers.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-19: approved, with these answers.**
  1. **Radar is Google Trends only (DISCOVERY §6), which corrects my brief.**
     - Running social collection for all 104 seeds costs about $80 per cycle, far beyond the owner's $19 Apify Starter test budget (D-018).
     - So approved radar queries drive **Trends** for every monitored seed.
     - **Social** collection continues only for seeds already enabled for social today (`entity_social_settings`), and it uses those seeds' approved radar queries in place of the fixed inputs. It doesn't expand to new seeds; that's the focus tier, later.
  2. **Fallback:** confirmed as you propose. Excluded terms (rejected, retired or evidence-gated) aren't used even if they're aliases. If nothing remains, the skip is reported.
  3. **Auto-approval applies to new saves only**; historical decisions are preserved. Confirmed.
  4. Everything else is as planned.

## 4. Completion report (written by owner)

- **Summary** ? New eligible radar saves receive radar-v1 approval. Scheduled runs recheck inputs, batch Trends at five, deduplicate social inputs and preserve plan IDs in run and observation JSON. The budget guard stops dispatch before another launch. Retirement counts complete cycles without a non-null measurement. Failed, pending, replayed and interrupted work cannot advance the affected streak.
- **Files and diff** ? See `git diff` and `git status --short`. Include new backend/alembic/versions/0009_radar.py and backend/app/repositories/radar.py. Modified plan model, repository and schema, collection service and repository, worker, Apify options, .env.example, tests and docs. No deletions.
- **Checks** ? With backend/.venv/Scripts on PATH, from backend:
  - `ruff check` ? All checks passed!
  - `ruff format --check` ? 69 files already formatted
  - `mypy app tests` ? Success: no issues found in 59 source files
  - Initial `pytest -q --tb=short` ? 1 failed, 166 passed, 1 warning, 12 errors in 46.55s. Extended test_baseline_sql to check all three ALTERs. Used a fresh local temp directory for Windows PermissionError.
  - `pytest -q --tb=short --basetemp ".pytest_cache/be015-$([guid]::NewGuid())"` ? 179 passed, 1 warning in 47.84s including PostgreSQL. Starlette warns about deprecated TestClient httpx support.
  - `alembic current` before edits ? 0008 (head). `alembic upgrade head --sql > $null` ? exit 0. Ran the Alembic check API against PostgreSQL in a rolled-back transaction to preserve the existing database at 0008. Output was "No new upgrade operations detected." Reproduce with:
```python
from app.core.database import engine
from alembic.config import Config
from alembic import command
with engine().connect() as db:
    db.begin()
    cfg=Config("alembic.ini")
    cfg.attributes["connection"]=db
    command.upgrade(cfg,"head")
    command.check(cfg)
    db.rollback()
```
- **Scope and review notes** ? Synthetic provider tests only. No paid or live provider runs. The old PATCH schema lacked retirement. It now accepts retirement of proposed or approved plans and rejection of automatic approvals, preserving the 409 on re-review of manual approvals. Excluded terms take precedence across repeated proposals. NULL quality placeholders count as empty. No scoring changes.
- **Follow-up before live scheduling** ? The approved social gate uses entity_social_settings existence. seed.py creates rows for every seeded entity, so all monitored seeds may qualify. This gate alone does not guarantee a small social subset. Verify coverage and costs before live use. Apply 0009 before running updated services.
- **Docs updated** ? DISCOVERY, ARCHITECTURE section 11, DATABASE, API_CONTRACTS and .env.example. From root, `python scripts/check_docs.py` ? docs lint: ok (197 files checked). `python scripts/sanitize.py --all` ? sanitize: ok. No markers added.

### D-019 revision after review

Scheduled collection launches Google Trends only. The cycle regression test confirms social settings exist and asserts the exact dispatch sequence. Explicit provider paths and normalization remain available. No live calls. Docs updated in DISCOVERY, ARCHITECTURE and .env.example.

From backend with the virtual environment on PATH

- `ruff check` produced All checks passed!
- `ruff format --check` produced 69 files already formatted
- `mypy app tests` produced Success: no issues found in 59 source files
- `alembic check` produced No new upgrade operations detected.
- `pytest -q --tb=short --basetemp ".pytest_cache/be015-$([guid]::NewGuid())"` produced 179 passed, 1 warning in 47.80s including PostgreSQL. Starlette warns about deprecated httpx support in TestClient.
- From root, `python scripts/check_docs.py` produced docs lint: ok (213 files checked). `python scripts/sanitize.py --all` produced sanitize: ok.

## 5. Review (written by reviewer: claude)

- **Re-run:** pytest 179 passed, including PostgreSQL; `alembic upgrade head` (0009) on the dev DB, then `alembic check` clean.
- **Radar Trends path:** auto-approval on new saves, per-seed terms batched at five with plan IDs preserved, budget stop, and retirement counting only complete successful cycles. **Passes.**
- **Decision: changes_requested (one item, a scope change from the owner after the plan).**
  1. **Blocking: switch off per-seed social collection (D-019, recorded today).**
     - The owner decided that social collection is **niche-first**: sample the archive-fashion niche and *recognise* designers and items, never run social searches per seed.
     - Your own follow-up shows the current gate (`entity_social_settings` exists) would qualify every seeded entity, which is the roughly $80-per-cycle risk against the $19 test budget.
     - Make scheduled cycles collect **Trends only** from approved radar plans. Social and video collection must not run per seed.
     - Keep the social providers and normalisation in place, since the niche collector (the next card) reuses them, but don't dispatch them from `collection_cycle`.
     - Update DISCOVERY, ARCHITECTURE §11 and `.env.example` to match. Add a test that a scheduled cycle with social settings present launches no social or video runs.
### Round 2 review (Claude)

- **Re-run:** pytest 179 passed, including PostgreSQL; ruff and mypy clean; `alembic check` clean; docs lint ok.
- **Diff:** `collection_cycle` now dispatches only `apify_google_trends` from approved radar plans. Social and video providers are kept but no longer dispatched (D-019). A regression test confirms that no social or video runs launch when social settings exist.
- **Decision:** accepted. The niche-first social collector follows as its own card.

## 6. Closure (written by user, or recorded on the user's behalf)
