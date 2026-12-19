# Fashion knowledge base

> **Status:** KB-1 implemented (D-015). The M6a search planner already consumes KB claims and entities (BE-012: `repositories/plans.py` reads `kb_claims` and `kb_entities`, and proposals carry claim IDs). The LLM used for planning and expansion is OpenAI (D-017). Semantic (vector) retrieval remains experimental · Last reviewed: 2026-12-19 (DOC-012).

A persistent, structured research system shared by Claude, Codex and the Archive
Ticker application. It holds what is *known* about each designer: its history, people,
collections, garments, terminology and relationships. Discovery ([DISCOVERY.md](DISCOVERY.md))
will use it to widen searches and support historical attribution. **It never
measures trends.** Observations and scores in the application database do that.

## 1. Layers

| Layer | Where | What | Status |
|---|---|---|---|
| **Raw research** | `data/knowledge_raw/` (gitignored, private) | Downloaded pages, API responses, harvest logs. Never committed. Deleted on request or when retention expires | Active |
| **Curated vault** | `data/knowledge_vault/` (gitignored, private), an Obsidian vault | Human-readable notes with `[[wikilinks]]`. Each catalog note carries its `entity_id`. Facts are written in our own words, with claim tables and citations (§4) | Active |
| **Authoritative store** | PostgreSQL revision 0006 | Entities, claims, citations, sources with permissions, dated relationships, terms, news and catalysts | Implemented |
| **Retrieval** | PostgreSQL full-text search, then pgvector | Search across claims, terms and permitted text; semantic retrieval for RAG | Planned |
| **Access** | A shared MCP server (planned) | One read and propose interface for Claude, Codex and the app | Planned |

From `backend/` with a migrated, seeded database, preview reviewed notes with
`python -m app.kb import --vault ../data/knowledge_vault --dry-run`.
Omit `--dry-run` to persist valid rows. PostgreSQL serves the authoritative
[reads](API_CONTRACTS.md). The importer never edits the vault or fetches URLs.
Review people and free text for privacy before import. Only curated scalar
frontmatter and Claims tables enter the store. Root guides and progress notes
without entity metadata or claims are skipped.

Sources require explicit public access. Unknown use rights stay unverified.
Retention can be indefinite, limited by day count or unverified. The importer
omits excerpts. Missing citations, ambiguous links and malformed rows produce
relative diagnostics while valid rows proceed. The count measures new note
origins, including those merged into existing relationships.

## 2. Entities and stable IDs

- **Designers** keep their catalog IDs: `entities.id` and the vault's `entity_id`.
- **New entity kinds** use the catalog UUIDv5 helper with `kind:canonical_name`.
  Supply the original entity_id before renaming to preserve identity.
  - `person`: founders, creative directors, collaborators (public figures in a
    professional role only);
  - `organization`: parent groups such as LVMH or Kering;
  - `collection`: a season or show, such as Dior Homme AW2008 "Lumière du Nord";
  - `item`: a named or iconic garment, such as Luster jeans, the L01 jacket or the
    Bloodluster jacket;
  - `aesthetic` and `cultural_reference`: for example indie sleaze, or the Daft Punk
    2006 stage wear;
  - `event`: news and the like (§6).
- A brand and its founder are always separate entities, for example
  [[Undercover]] and [[Jun Takahashi]].

## 3. Sources and permissions

Each source records:

- publisher, URL, title, language, publication date and access date;
- source type: encyclopedia, structured data, brand, press, archive, forum or
  marketplace;
- licence: CC0, CC BY-SA, copyrighted or unknown;
- **permission fields** (`allowed`, `denied` or `unverified`): commercial use,
  redistribution, retention period, and AI processing;
- access conditions.

Rules:

- **Sources behind a login, paywall or robots exclusion are not collected.**
- Unknown permissions are `unverified`, which means no commercial reuse and no sending
  to AI providers until reviewed, per DATA_POLICY.
- Wikidata facts (CC0) can be stored as facts.
- Wikipedia (CC BY-SA) and press text are stored as facts **in our own words**, with
  citations. At most one short excerpt per claim, and only where the licence allows it.

## 4. Claims

The unit of knowledge is a **claim**: one fact, citable and dated.

| Field | Meaning |
|---|---|
| `claim_id` | Stable within the note, for example `dior-c0007` |
| `subject` | The entity, as a wikilink in the vault and an ID in the database |
| `predicate` | `founded_by`, `founded_in`, `based_in`, `creative_director_of`, `designer_of`, `designed`, `part_of`, `signature_item`, `collaborated_with`, `owned_by`, `known_as`, `influenced_by`, `worn_by` (public figures only), `associated_aesthetic`, `succeeded`, `launched` |
| `object` | An entity link or a typed value |
| `valid_from` / `valid_to` | The dates the claim applies to, at the precision known (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`). `valid_to` is empty while ongoing |
| `confidence` | `high`, `medium` or `low` |
| `verification` | `unverified`, `single_source`, `corroborated`, `disputed` or `rejected` |
| `sources` | One or more Sources notes |
| `note` | Conflicts and caveats, for example "Wikipedia list 2005; prose 2004" |

In the vault, claims sit in a `## Claims` table on the subject's note (see
[[Claim format]] in the vault), so the BE-010 importer can parse them. The narrative
sections link entities for people to read.

Brand-side `has_creative_director` becomes person-side `creative_director_of`.
Matching directed relationships with the same dates and precision share a claim
and merge citations. Each note retains its own claim key. Replaying a key can
add citations, but changed claim content produces a conflict. Plain objects
remain text. For `known_as`, use a note such as `type=alias;lang=fr; free text`.
Optional script and language stay null when omitted.

**Dated relationships** are the claims whose object is an entity. They support
**historical attribution**. For example, an AW12 Dior Homme
piece is attributed to Kris Van Assche, not Hedi Slimane, because the
`creative_director_of` claims are dated.

## 5. Terms for search expansion

Each entity carries **terms**. Each term has a language, script and a type:

- alias;
- romanization;
- native script, for example エディ・スリマン;
- product or model name;
- collector slang;
- hashtag form.

Every term is backed by a claim. Terms feed the query generator in DISCOVERY §3, **under
DISCOVERY's constraints:**

- A cycle's queries start from seed names, their aliases and verified creative
  directors only.
- A catalogued item or product term, such as "Luster jeans", **cannot start a query
  on its own.** It is used only after collected evidence in the current data surfaces
  it for that seed, and it is tracked only after review.

The knowledge base tells the engine *how* to search for what the evidence surfaces:
spellings, scripts, model names. It does not decide *what* to search for.

## 6. News and event intelligence (separate layer)

News is **catalyst intelligence, not measurement**.

- `news_items`: source, URL, title, publication date, language, and a short summary in
  our own words.
- `news_mentions`: links to entities, with confidence.
- `catalysts`: a hypothesis created from news, for example "a viral photo of a public
  figure in Hedi-era Saint Laurent leather may raise interest in Hedi Slimane and
  Saint Laurent leather jackets". It has a status: `open`, `confirmed`, `refuted` or
  `expired`.
  - A catalyst is **confirmed only by measured observations** crossing the D-014
    windows. It is refuted when those windows show no move.
  - Open catalysts raise research and collection priority, for example by moving a
    seed into the DISCOVERY focus tier. They never change scores.
  - Confirmed catalysts appear as drivers beside the trend, like news on a stock page
    (D-013).
- **The news provider needs the owner's approval** under DATA_POLICY before any
  collection. Its source note comes with that provider choice, which is separate from BE-010.

## 7. Retrieval, RAG and MCP (planned)

- **Full-text search:** PostgreSQL `tsvector` over claims, terms and permitted
  summaries, using the `simple` configuration plus `unaccent`, to cover multilingual
  names.
- **Semantic retrieval:** `pgvector` embeddings of our own-words summaries and of
  permitted excerpts only. Choosing an embedding model (local or paid) is an owner
  decision (P4 and O5).
- **Experimental candidate (not adopted):** a local prototype tested fused full-text and cosine retrieval, using a
  local multilingual E5 model (384 dimensions) over planner-eligible facts. It found an owner-taught item by its
  Japanese alias and by its product code. The model choice, durable vectors keyed by claim, model revision and
  input digest, and production indexing all stay **open** (P4 and O5). This is separate from D-017, which covers
  only the LLM that plans searches.
- **Similarity is never verification.** A retrieval match is a lead. Only cited claims verify facts.
- **Retrieval serves both engines:** the trend engine (query planning and entity resolution) and the parked
  sourcing engine (identifying listed garments). See [ARCHITECTURE.md](ARCHITECTURE.md) §11.
- **RAG:** the query generator and analysis retrieve claims and catalysts with their
  citations. Generated text must cite claims and never invent measurements.
- **MCP server:** read tools (search entities, get entity, claims, and relationships
  as of a date, terms, news, catalysts, trend) and *propose* tools (`propose_claim`,
  `propose_catalyst`) that enter a review queue. It is local only (D-007, D-008).

## 8. Privacy and compliance

- **Public figures** appear only in their professional role. There is no personal
  data about private individuals, and no post authors (D-011).
- **Raw research stays private and gitignored.** Restricted material is never stored.
- **The vault is private** (under `data/`). Publishing any part of it is a release
  decision.
- **Commercial use** of the knowledge base inherits its sources' permissions. Anything
  `unverified` is not used commercially.

## 9. Phasing

1. **KB-0.** Research into the vault: designer notes, people, collections,
   items, sources and events, with claim tables.
2. **KB-1 (BE-010).** PostgreSQL schema for knowledge entities, claims, citations,
   sources with permissions, terms, news and catalysts, plus a vault importer,
   indexed full-text vectors for claims and terms, and two local read endpoints.
3. **KB-2.** Full-text search and terms feeding the discovery query generator (M6).
4. **KB-3.** pgvector, RAG and the MCP server, once the embedding model and news
   provider are approved.
