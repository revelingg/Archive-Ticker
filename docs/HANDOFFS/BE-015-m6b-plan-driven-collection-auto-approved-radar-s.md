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
