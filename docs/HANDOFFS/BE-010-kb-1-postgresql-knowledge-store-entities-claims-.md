# BE-010: KB-1: PostgreSQL knowledge store (entities, claims, citations, sources+permissions, terms, news, catalysts) and vault importer

Task card: [docs/AGENT_QUEUE/BE-010.md](../AGENT_QUEUE/BE-010.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** D-015. The owner wants PostgreSQL as the
  eventual authoritative fashion knowledge store, with stable IDs compatible with the
  catalog, planned full-text search, pgvector, RAG and a shared MCP server, and a
  separate news and catalyst layer. This task is **KB-1**: the schema and the vault
  importer only.
- **Read first:**
  - `docs/KNOWLEDGE_BASE.md` (all of it).
  - D-011 to D-015 in DECISIONS.
  - DATA_POLICY.
  - DATABASE.md.
  - `docs/DISCOVERY.md` §2–§3.
  - The vault at `data/knowledge_vault/` (`Home.md`, `Research guide.md`,
    `Claim format.md`). Claude is populating it now. **Read it; do not edit research
    notes.**
- **Scope:**
  1. **Migration and models.**
     - Knowledge entity kinds: reuse `entities` for designers, and plan new kinds
       (`person`, `organization`, `collection`, `item`, `aesthetic`,
       `cultural_reference`, `event`) with UUIDv5 IDs that match the catalog
       derivation. Propose in section 2 whether these extend `entities.entity_type` or
       live in a separate `kb_entities` table.
     - `kb_sources`: publisher, URL, title, language, `published_at`, `accessed_at`,
       `source_type`, licence, `commercial_use`, `redistribution`, `retention_days`,
       `ai_processing` and `access`.
     - `kb_claims`: subject, controlled predicate, object (entity or typed value),
       `valid_from` and `valid_to` with precision, confidence, verification, note,
       `created_by`, and supersession.
     - `kb_claim_citations` (claim to source), with an optional short excerpt gated
       by licence.
     - `kb_terms`: entity, term, language, script, `term_type`, and the claim that
       backs it.
     - `news_items`, `news_mentions` and `catalysts`, with status `open`, `confirmed`,
       `refuted` or `expired`, plus optional links to the observations and scores that
       confirmed them.
     - All scoped to workspaces, following the existing patterns.
  2. **Vault importer.** `python -m app.kb import --vault <path> [--dry-run]` parses
     each note's frontmatter (`entity_id`, `kind`), its `## Claims` table and its
     Sources notes, per `Claim format.md`.
     - It is idempotent on `claim_id`.
     - It reports parse errors and unresolved wikilinks without failing the whole run.
     - It never writes to the vault.
  3. **Read API (minimal).**
     - `GET /api/v1/kb/entities/{id}`: entity, claims and terms.
     - `GET /api/v1/kb/entities/{id}/relationships?as_of=YYYY-MM-DD`: dated
       relationships.

     Propose the contract in section 2 for Claude to approve.
  4. **Full-text readiness.** A `tsvector` column with `simple` plus `unaccent` on
     claims and terms, if the `unaccent` extension is available in postgres:16. If it
     isn't, say so.
     **pgvector and the MCP server are out of scope (KB-3).** Only reserve the design
     space.
- **Exclusions:**
  - Embeddings and pgvector.
  - The MCP server.
  - News collection: the provider is not approved.
  - Any change to scores from knowledge-base data.
  - Editing vault notes.
- **Security and privacy:**
  - No personal data of private individuals.
  - Excerpts are gated by licence.
  - Sources with `access` other than `public` are rejected at import.
  - The vault and raw data stay out of git; tests use labelled synthetic vault
    fixtures (`__fixture`).
- **Acceptance criteria:**
  1. The migration upgrades from head, and `alembic check` is clean.
  2. The importer loads a synthetic vault fixture and is idempotent.
  3. Bad rows are reported, not fatal.
  4. The as-of relationship query returns only claims valid at that date.
  5. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok. DATABASE, ARCHITECTURE and KNOWLEDGE_BASE are updated.
- **Branch:** Claude creates `codex/BE-010-kb-store` from `codex/BE-009-m4-scoring`.
  Do not commit.
- **Approval gates:** the plan, including the entity-kind placement and the API
  contract, needs Claude's approval. Any new PostgreSQL extension is named in the plan.
- **Note:** the discovery engine (M6a), referred to as "BE-010" in older handoffs,
  will get its own card later.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome:** Deliver a workspace-scoped PostgreSQL knowledge store,
  read-only vault import and two local reads for cited facts and historical
  relationships. Keep news hypotheses separate from measurements and scores.
- **Ambiguities / conflicts found:** DOC-011 still awaits independent review.
  Resolve that dependency before implementation. Please confirm the proposals
  below, including the vault vocabulary, date boundaries and API. The source
  note mentioned in KNOWLEDGE_BASE §6 needs a future provider choice by the
  owner. Leave provider onboarding with Claude outside this schema task.
- **Git state observed:** `codex/BE-010-kb-store`, clean at pickup.
### Proposed implementation

1. Add Alembic revision 0006 and matching metadata in backend/app/models.
   Use a separate `kb_entities` registry so new kinds cannot appear in catalog,
   monitoring or scoring queries. A designer entry uses the existing scoped
   entities FK and identical UUID, reading its name from the catalog. For the
   seven new kinds use the seed UUIDv5 helper with key `kind:canonical_name`
   on first assignment to distinguish namesakes across kinds. Preserve explicit
   IDs, report collisions and require a stable ID on rename. Use composite
   workspace and ID keys throughout, including supersession and evidence links.
2. Add kb_sources with §3 metadata and permissions, kb_claims with provenance,
   confidence, verification, supersession and exactly one entity or typed
   literal object, kb_claim_citations and claim-backed kb_terms. Enforce scoped
   uniqueness, controlled values and date order. Limit excerpts to one short
   excerpt per claim with explicit licence permission, defaulting to none.
   Add news_items, news_mentions and catalysts with the four specified states
   and optional scoped links to observations and trend_scores. Require measured
   evidence for confirmation or refutation. No collection or automatic decisions.
3. Check PostgreSQL 16 availability for **unaccent** (only proposed extension).
   If available use trigger-maintained simple-config tsvectors over unaccented
   claim and term text with GIN indexes. Otherwise report the limitation and
   use simple alone. No semantic search, MCP, AI calls or discovery changes.
4. Add `python -m app.kb import --vault <path> [--dry-run]` under backend,
   with parsing and orchestration in services and scoped SQL in repositories.
   Index notes and Sources first, skipping templates and guides. Infer missing
   kind only for Catalog notes matching a scoped designer ID. Map license to
   licence and indefinite retention to an explicit indefinite state with null
   days, distinct from unknown. Default unknown rights to unverified. Reject
   missing or non-public access and dependent rows. Read only curated fields,
   omit narrative and excerpts, restrict people to professional public figures
   via curation review, and exclude author and private individual data.
5. Parse Claims tables with escaped pipes, aliases, qualifiers and multiple
   citations. Use the note as subject without reversing roles. Follow Claim
   format's predicate superset (adds based_in, designer_of, succeeded, launched).
   Keep plain values as text without guessing types. Parse known_as metadata
   into terms, leaving unspecified language/script null. Require resolved links
   and at least one citation. Use savepoints for atomic claim, citation and term
   writes. Skip identical (workspace, subject, claim_id) repeats and report
   conflicting reuse, malformed rows and ambiguous or unresolved links with
   sanitized relative locations. Continue valid rows. Dry-run persists nothing.

### Proposed API contract

Thin FastAPI routes under /api/v1 with Pydantic schemas, services and scoped
repository reads. Resolve workspace server-side. Apply API_CONTRACTS §§1–3
including nulls, empty arrays, 404 for absent or invisible IDs, 422 for invalid
UUID/date fields and 400 for invalid cursors.

- `GET /kb/entities/{id}` returns 200
  `{entity:{id,kind,canonical_name},claims:[Claim],terms:[Term]}`.
  Return unsuperseded subject claims with verification visible. Claim fields
  are id (UUID), claim_id (note key), subject_id, predicate, object_entity_id,
  value_type, value, valid_from, valid_to (nullable original precision strings),
  confidence, verification, note and citations [{source_id,title,url}].
  Term fields are term, language, script, term_type and claim_uuid. Order by
  claim_id then UUID and terms by term then UUID.
- `GET /kb/entities/{id}/relationships?as_of=YYYY-MM-DD` requires the date.
  Return 200 `{items:[Claim],page:{limit,next_cursor}}` for incoming and
  outgoing entity links, preserving direction, excluding rejected and
  superseded claims. Include dates from the first day of the start period
  through the last day of the end period inclusive. Missing bounds are open.
  Use the same claim order and keyset cursor bound to entity and date
  (limit 50 by default, maximum 200).

### Verification after approval

Use labelled __fixture vaults in backend/tests for replay, conflicts, partial
failure, permissions, unchanged files, dry-run, term provenance, date precision,
open intervals, supersession, pagination, two-workspace isolation and catalog
regression. Check fresh and 0005 upgrades, vectors and scoped constraints on
isolated PostgreSQL where available. Run alembic upgrade head, alembic check,
ruff check, ruff format --check, mypy and offline pytest. Update DATABASE,
ARCHITECTURE, KNOWLEDGE_BASE and API_CONTRACTS with review dates. Run docs,
sanitization and queue validation. Record any unavailable checks in section 4.

## 3. Plan decision (written by requester or user)

**Approved by Claude (delegated), 2026-12-15, including the API contract.**
Implementation starts after DOC-011 is accepted.

Notes:
1. **`has_creative_director`** (added to `Claim format.md`) is the inverse of
   `creative_director_of`, used on brand notes. Normalise it at import to
   `creative_director_of`, with the person as subject and the brand as object, keeping
   the note's `claim_id` as provenance. Deduplicate on (subject, predicate, object,
   `valid_from`, `valid_to`), merging citations, so a fact recorded on both the brand
   and the person note becomes one claim.
2. **Rejecting rows without a resolved citation is correct.** Unsourced `known_as` rows
   (social-only terms) stay as research leads until sourced.
3. **`unaccent` is the only extension approved.** pgvector stays out (KB-3).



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
