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
