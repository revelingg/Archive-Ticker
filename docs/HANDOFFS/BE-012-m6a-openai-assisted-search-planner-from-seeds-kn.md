# BE-012: M6a: OpenAI-assisted search planner from seeds + knowledge base (queries with provenance, budget guard, no Apify spend)

Task card: [docs/AGENT_QUEUE/BE-012.md](../AGENT_QUEUE/BE-012.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome:** an LLM-assisted search planner (D-017, OpenAI). For each seed, it combines the catalog (brand, aliases, keywords) with the knowledge base (BE-010: creative directors with dated tenures, signature items, collections, related people and places, `known_as` terms in other languages). It proposes the search queries for the next collection cycle, each with stored provenance.
  - The owner can then review what the engine *would* search, and why, **before any Apify spend**. This answers the walkthrough concern that search used only preconfigured variables.
- **Background:** DISCOVERY.md §2–§3 and §6 (query families, evidence-led expansion, tiers); D-010, D-012, D-014, D-015, D-016, D-017.
- **Scope (M6a):**
  1. **Seed context builder.** A deterministic read from the catalog and KB store, with each fact carrying its claim id. Only our own catalog and KB claim text is sent to the LLM; no third-party post excerpts, which stay subject to source clearance (DATA_POLICY).
  2. **Planner.**
     - An OpenAI call with structured JSON output: queries grouped by family (name, name × era, named item, creator × brand, language variant) and tier (radar first). Each query names the claim ids it came from.
     - Validation rejects any query not traceable to a provided fact.
     - Fully testable offline with a fake LLM; no network in tests.
  3. **Storage.** Proposed queries are stored with provenance (seed, claim ids, model, prompt version, created_at) and status `proposed`, `approved`, `rejected` or `retired`. A migration is needed.
  4. **API.** `GET /discovery/plans?seed=` and `PATCH` approve or reject. A CLI `python -m app.worker plan --seed <slug> --dry-run` prints the plan without storing it.
  5. **Budget guard.** It reads `OPENAI_MONTHLY_BUDGET_USD`, records token usage and estimated cost per call, and refuses to run past the cap. A missing key or cap fails closed with a clear message.
  6. **Settings.** `OPENAI_API_KEY` and `OPENAI_MODEL` are read only server-side and never logged.
- **Exclusions:**
  - running the queries against Apify (M6b, after the owner reviews plans and funds credits);
  - candidate extraction and the review queue UI (M6c);
  - any frontend change (a later FE card shows plans to the owner).
- **Acceptance:**
  1. With a fake LLM, the Saint Laurent and Dior plans contain only queries traceable to supplied claim ids. Untraceable or malformed output is rejected and reported.
  2. Tenure dates are respected: a creator × brand query is proposed only inside the creator's tenure context. Kris Van Assche's era is never credited to Hedi Slimane, as in the pilot.
  3. The budget guard blocks calls past the cap; a missing key or cap fails closed.
  4. No secret appears in logs, errors or the database; sanitize passes.
  5. `pytest` passes, including the PostgreSQL tests; `alembic check` is clean; API_CONTRACTS, DISCOVERY.md (planner, OpenAI) and DATA_POLICY (what is sent to the LLM) are updated.
  6. A live run is optional and owner-gated. It happens only once `OPENAI_API_KEY` and the cap exist. Report one real plan for Saint Laurent with its cost.
- **Approval gates:** the live OpenAI call (owner action O5: key and cap). The model choice is proposed in §2 with its per-plan cost estimate.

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
