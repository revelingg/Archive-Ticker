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

- **Restated outcome:** Produce reviewable, claim-backed search proposals from seed and KB facts, with explicit tenure checks and capped OpenAI usage. No collection, frontend, scoring or live calls in this task run.
- **Ambiguities / conflicts found:** Claude to confirm the following interpretations at approval. Catalog aliases and keywords provide context only unless supported by a real KB claim. Skip seeds without traceable claims and report why. Preserve D-014 first-cycle limits (brand, aliases, directors), keeping other families behind evidence requirements. Dry-run skips proposal writes but must account for any billable call.
- **Git state observed:** `codex/BE-012-m6a-search-planner`, clean at pickup.

- **Proposed plan**
  1. In backend/app repositories and services, resolve the workspace seed and assemble stable catalog and KB context including dated directors, collections, items, people, places and known_as terms. Exclude rejected and superseded claims. Allowlist only owned facts and IDs for transmission. Exclude excerpts, source documents and private metadata.
  2. Add an injectable httpx OpenAI client and strict Pydantic output schema for the five requested families, radar first. Bind each proposal to supplied claim IDs and reconstruct permitted terms from cited facts. Reject malformed batches, unrelated IDs, unsupported combinations and creator queries lacking a matching brand and tenure interval. Report sanitized reasons.
  3. Propose configurable GPT-4.1 mini. Illustrative estimate for one plan at assumed USD 0.40/M input and 1.60/M output is USD 0.0024 for 4,000 input and 500 output tokens. These rates and model availability are unverified offline. Require verified pricing before enabling live use. Keep key and model settings server-side and out of logs. Fail closed on missing key, invalid or absent cap, or unpriced model.
  4. Add SQLAlchemy models and a new Alembic revision for workspace proposals, claim links and a shared monthly call ledger. Serialize reservations against the configured USD cap using conservative input and output bounds before dispatch. Reconcile actual tokens and estimated cost even on validation failure. Preserve reservations on unknown usage to prevent overspend.
  5. Store seed, query, family, tier, claim references, model ID, prompt version, timestamp and constrained proposed/approved/rejected/retired status. Add worker plan --seed <slug> with optional --dry-run. Add thin /api/v1 GET /discovery/plans?seed=<slug> with cursor pagination and PATCH /discovery/plans/{id} for proposed to approved or rejected. Scope reads and writes in repositories and return 404 across workspaces.
  6. Test offline with labelled Saint Laurent and Dior fixtures, including Slimane versus Van Assche, tenure boundaries, multilingual terms, first-cycle limits, invalid outputs, payload filtering, redaction, missing settings, concurrent budget exhaustion, dry-run, persistence and API isolation. Run Ruff lint and format checks, type check, pytest including PostgreSQL, migration upgrade and schema drift checks. Update API_CONTRACTS, DATABASE, DISCOVERY, DATA_POLICY and ARCHITECTURE with dated reviews. Run docs, sanitizer and queue checks. Leave live Saint Laurent verification to the owner under O5.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-17: approved, with these answers.**
  1. **Catalog aliases and keywords are traceable facts too.** They are first-party, owner-approved catalog data, and D-014's first cycle is exactly brand, aliases and creative directors. Give them stable references (for example `catalog:alias:<id>` and `catalog:keyword:<id>`) and accept them as provenance alongside KB claim ids. Everything else (eras, named items, people and places) must cite KB claims.
  2. **Seeds with no traceable facts** are skipped and reported. With rule 1, every active seed has at least its name.
  3. **D-014 first-cycle limits:** yes, keep them. The other families stay behind their evidence requirements; mark them `tier`, `family` and `requires_evidence` so later cycles can unlock them.
  4. **Dry runs** still reserve and reconcile any billable call.
  5. **Model:** configurable; `gpt-4.1-mini` is fine as the proposed default. Keep prices in configuration, and fail closed when the configured model has no verified price. The owner verifies current pricing and availability at O5; record the price source and date in DATA_POLICY or the provider note.
  6. Everything else is as planned: storage and API, ledger serialization, tests, and docs including DATA_POLICY (exactly what is sent to OpenAI).

## 4. Completion report (written by owner)

- **Summary** Implemented the radar planner, scoped review API, CLI, persistent proposals and serialized monthly accounting. Strict output must match exact generated choices including tenure, evidence flag and references. Dry runs still settle usage.
- **Files** Added backend planner modules in models, schemas, repositories, services and providers, revision 0007 and test_plans__fixture.py. Updated tables, catalog routes, cursors, worker, baseline, catalog and offline tests, five docs and coordination records. No deletions.
- **Diff** Use git diff and git status --short to include new untracked files in review.
- **Commands and results** The system Python launcher was inaccessible. Used the backend virtual environment. From backend, after correcting fixture compilation, import and typing issues and updating exact route and table counts:
  - `ruff check` returned All checks passed!
  - `ruff format --check` returned 64 files already formatted
  - `mypy app tests` returned Success: no issues found in 56 source files
  - `pytest -q -m "not postgres" --basetemp=.pytest_cache/be012f --tb=short` returned 78 passed, 63 deselected, 1 warning in 3.87s (Starlette TestClient deprecation).
  - `alembic heads` returned 0007 (head). `alembic upgrade head --sql` generated through 0007 ending in COMMIT. Offline metadata comparison passed.
- **Tests not run / follow-up** Dispatch prohibits networking. Claude to run PostgreSQL pytest, online upgrade and alembic check before acceptance. Concurrency exercised on SQLite only. Fake model and synthetic facts only. No live OpenAI or Apify calls. O5 owner verification of model availability, pricing source, date and context bound remains pending before a Saint Laurent preview and real cost report.
- **Implementation choices** Claim links use a JSON snapshot of KB UUIDs and catalog references per proposal. The shared ledger reserves the configured full context plus output bound. No scope changes.
- **Docs updated** API_CONTRACTS, DATABASE, DISCOVERY, DATA_POLICY and ARCHITECTURE. From root, `python scripts/check_docs.py` returned docs lint: ok (100 files checked). `python scripts/sanitize.py --all` returned sanitize: ok. No allow markers.

### Revision 1 (2026-12-17)

Addressed section 5 items 1–4 in the planner service, schemas, model and new
migration 0008. Radar v2 merges equivalent searches and keeps each claim's
interval and precision in tenures. Creator text omits dates and redundant
brands. Only KB collections produce era searches. Updated API_CONTRACTS,
DATABASE and DISCOVERY. Synthetic Saint Laurent coverage verifies the stored
API response for both Vaccarello claims and Yves Saint Laurent.

Backend virtual environment, after import sorting and extending test_offline
to verify the new ALTER statements alongside the original CREATE TABLE:

- `ruff check` returned All checks passed!
- `ruff format --check` returned 65 files already formatted
- `mypy app tests` returned Success: no issues found in 56 source files
- `pytest -q -m "not postgres" --basetemp=.pytest_cache/be012r2 --tb=short` returned 79 passed, 64 deselected, 1 warning in 3.91s (Starlette TestClient deprecation).
- `alembic heads` returned 0008 (head). `alembic upgrade head --sql` emitted the JSON column, temporary default removal and COMMIT.
- Root `python scripts/check_docs.py` returned docs lint: ok (132 files checked). `python scripts/sanitize.py --all` returned sanitize: ok.
- Claude to rerun PostgreSQL tests, upgrade and alembic check for 0008. No network or live calls during dispatch.

## 5. Review (written by reviewer: claude)

- **Inspected:**
  - the providers, services, repositories, models and schemas for plans; migration 0007; `test_plans__fixture.py`;
  - the route and worker wiring; DATA_POLICY, API_CONTRACTS and DATABASE.
- **Re-run:**
  - full `pytest` 141 passed, including PostgreSQL;
  - `alembic upgrade head` on the dev DB, then `alembic check`: no new operations.
- **Real-data probe:** I ran `repo.facts` and `candidates` for Saint Laurent from the live DB, with no OpenAI call: 56 facts gave 38 choices.
- **What passes:**
  - **Traceability by construction:** the LLM can only select exact pre-built choices (strict schema plus an exact-match check).
  - **Payload:** an allowlist of our own catalog and KB facts; no excerpts, notes or authors.
  - **Key handling:** `SecretStr`; generic errors; `store: false`.
  - **Fail-closed settings**, including an unverified model or price.
  - **Budget:** reserve, then settle; the reservation is kept on unknown usage.
  - Workspace scoping and dry-run accounting.
- **Decision: changes_requested.** The core deliverable is a plan the owner reviews before spending on collection, and its query text must work as a search.
  1. **Blocking: dates in the query text.** Creator queries read "Hedi Slimane Saint Laurent 2012-03–2016-04" and "Anthony Vaccarello Saint Laurent 2016-04–2026-10-09". These are first-cycle (not evidence-gated), so they would be searched literally and return almost nothing.
     - `creator_brand` query text must be "{person} {brand}".
     - Carry the tenure as structured fields on the proposal (for example `tenure_from` and `tenure_to` with precision) for attribution and display. Store them and expose them in the API.
     - Drop the date-only `name_era` choices derived from tenures: a date range isn't a search. `name_era` should come only from named collections or eras in KB claims.
  2. **Blocking: duplicate choices.** Vaccarello appears twice (two claims with different date precision). Merge choices with the same query text into one, with the union of `claim_ids`, so a plan can't repeat a search.
  3. **Blocking: self-pairs.** "Yves Saint Laurent Saint Laurent": when the person's name already contains the brand term (case-insensitive), the query is the person's name alone.
  4. **Tests:** cover each item with the real-shaped Saint Laurent facts: two Vaccarello claims merge; the Yves Saint Laurent founder; tenure fields stored and served; no ISO date in any query text.
- **Non-blocking:** the system prompt could ask for a balanced mix of families within the radar limit. Fine for now.

### Round 2 review (Claude)

- **Re-run:** pytest 143 passed, including PostgreSQL; ruff and mypy clean; `alembic upgrade head` (0008) on the dev DB; `alembic check` clean.
- **Real-data probe:** Saint Laurent now gives 22 choices and Dior 40, with **0 duplicates and 0 dated query texts**.
  - Creator searches read as people type them: "Hedi Slimane Dior", "Kris Van Assche Dior", "Anthony Vaccarello Saint Laurent".
  - The founder self-pair collapses to "Yves Saint Laurent".
  - Tenures are carried as structured `tenures` with their claim ids (Slimane 2000-07 to 2007-07; Van Assche 2007 to 2018, two corroborating claims each), so attribution survives without dates in the query.
- **All four findings fixed with tests. Decision: accepted.**
- **Remaining, owner-gated (O5):** the first live OpenAI plan, once the key, cap and verified price are configured.

## 6. Closure (written by user, or recorded on the user's behalf)
