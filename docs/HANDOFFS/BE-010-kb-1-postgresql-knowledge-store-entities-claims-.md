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
