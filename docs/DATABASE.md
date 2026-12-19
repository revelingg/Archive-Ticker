# Archive Ticker database

> **Status:** v7, M4, KB-1 and M6a · Last reviewed: 2026-12-19 (BE-016). Owner: Codex.

[Specification](SPECIFICATION.md) §§7, 8.1 and
24.19 define PostgreSQL as the source of truth, SQLAlchemy 2.x for mappings
and Alembic for migrations. Use `archive_ticker` for the database identifier
([D-003](DECISIONS.md)).

Revision `0001` implements users, workspaces, workspace_members, entities,
entity_aliases, entity_relationships, keywords, keyword_aliases, keyword_entity_links,
data_sources, ingestion_runs, source_records, observations and trend_scores on
PostgreSQL 16. Revision `0002` adds keyword_discoveries and discovery_evidence.
Revision `0003` adds `entity_social_settings` and social retention fields.
The settings primary key (workspace_id, entity_id) references the same pair
on entities. Search_query defaults at seed to the canonical name and
instagram_hashtag to lowercase ASCII alphanumerics after NFKD folding.
Revision `0005` extends the score label constraint and adds nullable rising membership.
Revision `0004` removes the brand profile column. Re-seeding replaces only
matching legacy hashtag defaults and disables any existing Reddit source.
Seed repeats preserve overrides. Revision `0006` adds the knowledge store below.
Recovery is forward-only. Other tables remain proposals.

Each social Actor stores its kind, term and available provider run ID in
request_json. A social-v1 snapshot uses the ingestion run UUID as collection_key,
no keyword or time window, and measured_at equal to collected_at. Its metadata
includes sample_size, components_present, components_total and record_ids
referencing the original scoped posts. A repeat capture appends observations
without refreshing the original record or its retention clock. Hashtag totals
have run provenance only. Evidence links store no text copies.

M3a serializes account-wide Apify admission and settlement with a PostgreSQL
transaction advisory lock. Each run records the ceiling in `cost_estimate` and
`request_json.reserved=true` until the provider reports a cost. Unsettled
reservations carry over across UTC month boundaries. Never release an abandoned
reservation without checking provider billing. Source health and evidence reads
stay workspace-scoped. One Trends delivery per entity and comparison group
has a content hash. Replays add no points. Conflicting replays fail for review.
New observations start at revision zero. The entity aggregate has no keyword ID.
The baseline is forward-only.
Use a reviewed corrective migration for changes after application.

The separate seed uses stable UUIDs for the local owner, default workspace,
membership and the 104 designers in `backend/app/seed_data/catalog.json`
(specification ?3.1 and D-010). Each entry has a canonical name, designer
type, optional origin country and an alias list. The 55 aliases include
verified alternatives and unverified search terms such as SLP and Raf Simmons.
The seed rejects duplicate normalized names or aliases before writing any rows.
The first M3a seed disables monitoring on seeded designers other than Saint
Laurent and adds Dior Jeans under Dior. It registers the Apify and CSV sources.
Further reruns preserve existing monitoring and source settings. Catalog reads select only this
workspace. M1 matches names and aliases by collapsed whitespace, case folding
and NFC, retaining accents and punctuation. Slugs remain stable on rename.
Manual aliases start unverified. A keyword uses its normalized spelling and
lowercase language tag for reuse. Manual links use type `manual` and confidence 1.

## Principles and scope

Under [D-007](DECISIONS.md), the MVP binds to localhost and runs without
login. Seed one owner user and one default workspace. Resolve that context
server-side and retain workspace scoping throughout. Invitations and workspace
switching are deferred. Any non-local exposure requires owner approval and
authentication first.

Preserve raw signals before scoring. Append observations and trace every claim
to its source, time, method and limitations. Keep missingness explicit and
private research workspace-bound even for a single user (§§1.2, 2.1–2.2,
6.1, 13, 24.4, 25). No provider access or redistribution is assumed.

**Proposed (Codex)** — The inventory below doubles as the column reference.
Each heading gives the table's scope and each opening sentence its purpose.

- **Global** covers shared catalog definitions and system registries. Accounts
  and provider settings remain restricted. Tracking a shared item is private.
- **Workspace** requires a workspace key or inherits one through the named parent.
- **Mixed** uses nullable `workspace_id`. NULL identifies explicitly shared
  catalog, permitted evidence or shared analysis, or a system-level run.
  Missing request context must never select shared scope by default.

Authorize every workspace operation and test isolation (§§7.2, 13, 24.4).
**Proposed (Codex)** — Resolve membership and role server-side. Scope repository
reads, writes, joins, exports, background jobs and aggregates to the authorized
workspace. In a transaction, validate every parent and evidence link against
that scope or an explicitly permitted shared record. Shared rows cannot depend
on private inputs. Test with two workspaces using identical names, guessed IDs,
cross-workspace inserts, indirect joins and counts. Verify denied writes leave
no side effects. Enforcement mechanisms remain open.

## Inventory and column reference

§§7.1–7.2 require UUID primary keys, UTC timestamps, scoped unique canonical
slugs and indexes on foreign keys, measurement and collection times, normalized
keywords and dashboard filters. §24.19 also calls for scoped alias uniqueness.
Keep common filters relational and reserve JSONB for variable metadata.

The baseline implements the column and constraint definitions for the tables
listed above. Proposed workflows for later milestones remain subject to review.
Each table includes `id uuid PRIMARY KEY` in addition to the listed fields.

- Bare fields are PostgreSQL `text`. A suffix after a colon gives another
  PostgreSQL type. `?` means nullable, otherwise NOT NULL. Use UTC `timestamptz`.
- `field->table` is a UUID FK to that table's id with **ON DELETE RESTRICT**
  throughout. Index each FK and each measured_at and collected_at. Archive
  referenced parents where appropriate. Policy-driven erasure needs a separate
  reviewed process.
- U denotes additional uniqueness, I an additional index, C a check. Omitted
  entries mean no additional rule. Treat NULLs as equal in U keys including
  shared scope (equivalent partial unique indexes where needed).
- JSON fields ending in `_json` have type `jsonb`. Use typed columns for
  frequently queried attributes. Validate variable payloads before persistence.

### Identity and workspaces

#### users — Global
Account identity for membership across workspaces.

**Proposed (Codex)** · `email, password_hash?, external_auth_subject?, created_at:timestamptz, updated_at:timestamptz, is_active:boolean`

U(email). Leave password_hash and external_auth_subject NULL and unused
until authentication is approved and implemented (§7.1, D-007). Never store plaintext passwords.

#### workspaces — Workspace
Root of a private research area, scoped by its own id.

**Proposed (Codex)** · `name, owner_user_id->users, created_at:timestamptz, updated_at:timestamptz`

I(owner_user_id, name). Keep ownership and membership consistent in one transaction.

#### workspace_members — Workspace
Connects an account to its workspace role.

**Proposed (Codex)** · `workspace_id->workspaces, user_id->users, role, created_at:timestamptz`

U(workspace_id, user_id). C role in owner, member (§24.4).

### Knowledge store (0006)

All nine tables use (workspace_id, id) as primary key and scope every reference
by workspace. Observations and trend_scores gain matching unique keys.

| Table | Contents and constraints |
|---|---|
| kb_entities | Kind and canonical name. Designers use their catalog ID and read their name from entities. Other names are unique per kind. |
| kb_sources | Public URL unique per workspace, publisher, title, language, publication and access dates, source type, licence, use rights and retention. Only limited retention has a positive day count. |
| kb_claims | Member creator, note key, subject, predicate, entity or typed literal, inclusive date bounds with precision, confidence, verification and note. A claim can have one direct successor via supersedes_id. |
| kb_claim_origins | Unique note entity and claim_id pair with content fingerprint and normalized claim UUID. |
| kb_claim_citations | Unique claim and source pair. At most one excerpt per claim, 1–240 characters, requiring explicit source permission under a known licence. |
| kb_terms | Term, type, optional script and language. One per backing claim, constrained to its subject. |
| news_items | Source, URL, title, publication timestamp, language and summary. |
| news_mentions | Unique news and entity pair with confidence. |
| catalysts | News, hypothesis, status and optional observation and score links. A trigger requires a measured observation for confirmed or refuted status. Open and expired need no evidence. |

Triggers maintain GIN-indexed `search_vector` columns for claim predicate,
value and note, and for term text. Revision 0006 installs `unaccent` when
available and otherwise uses the `simple` configuration alone.

### Catalog and knowledge graph

#### entities — Mixed
Catalog nodes for designers, collections, garments, models, people and other
fashion concepts.

**Proposed (Codex)** — Use `entity_type = designer` so aliases, graph edges,
scores and private watchlists all reference the same identity (D-007.5).

**Proposed (Codex)** · `workspace_id?->workspaces, canonical_name, slug, entity_type, parent_entity_id?->entities, origin, origin_country?, category?, description?, status, monitoring:boolean, created_at:timestamptz, updated_at:timestamptz`

U(workspace_id, slug). I(workspace_id, entity_type, status).
C origin in seed, manual, discovery. Label seed entities `seed`, manually
created entities `manual` and entities created by discovery approval `discovery`.
C for designer entities, status in active, archived, pending.
C parent differs from self. Require a parent visible in the child's scope.
Use the parent for hierarchy and typed edges for other relations.

#### entity_aliases — Inherits entity scope
Alternate names with verification and optional evidence visible in that scope.

**Proposed (Codex)** · `entity_id->entities, alias, normalized_alias, verification_status, source_record_id?->source_records`

U(entity_id, normalized_alias). I(normalized_alias). Review ambiguous matches.

#### entity_relationships — Mixed
Directed claims between two catalog nodes, such as `founder_of` or `collaboration`.

**Proposed (Codex)** · `workspace_id?->workspaces, source_entity_id->entities, target_entity_id->entities, relationship_type, confidence:numeric, evidence_reference?->source_records`

I(workspace_id, source_entity_id, relationship_type). C source and target differ.

#### keywords — Workspace
Tracked terms with normalized spellings and discovery origin.

**Proposed (Codex)** · `workspace_id->workspaces, keyword, normalized_keyword, language, status, monitoring:boolean, discovery_method, created_by_user_id?->users, created_at:timestamptz, updated_at:timestamptz`

U(workspace_id, normalized_keyword, language). I(normalized_keyword).
I(workspace_id, status). C status in active, paused, archived.
C discovery_method in manual, search_suggestion, AI, source_mention, import.

**Proposed (Codex)** — The worker loads only entities and keywords with
`status = active` and `monitoring = true` in the run's scope. A shared
entity's flag controls shared collection only. Keep private tracking in
workspace watchlists and never derive a shared flag from their contents.

#### keyword_aliases — Workspace
Variant spellings inherit the target keyword's workspace and language.

**Proposed (Codex)** · `keyword_id->keywords, alias, normalized_alias`

U(keyword_id, normalized_alias). C both spellings nonblank. On keyword merge,
verify the target belongs to the discovery's workspace and store candidate_text
and normalized_candidate as the alias pair in the merge transaction. Reuse
an existing match for that keyword.

#### keyword_entity_links — Workspace
Maps a keyword to a visible entity within the keyword's workspace.

**Proposed (Codex)** · `keyword_id->keywords, entity_id->entities, relationship_type, confidence:numeric, verified_at?:timestamptz`

U(keyword_id, entity_id, relationship_type).

### Sources and evidence

#### data_sources — Global
Provider registry with policy review state separate from operational enablement.

**Proposed (Codex)** · `name, provider_type, documentation_url, approval_status, enabled:boolean, expected_cadence_hours?:numeric, configuration_json, created_at:timestamptz, updated_at:timestamptz`

C expected_cadence_hours > 0 when known. NULL means unknown cadence
and yields NULL for is_stale.
C approval_status in pending, approved, denied, revoked. Default pending and
disabled. C enabled implies approved. I(approval_status, enabled). Require a
policy record and check the specific method, workspace and intended use before
collection. No credentials in configuration.
**Proposed (Codex)** Derive operational health (healthy, delayed, rate-limited)
from recent `ingestion_runs` visible in scope without storing it on the provider
record (§24.5).

#### source_records — Mixed
Permitted item metadata or restricted reference for a provider response.

**Proposed (Codex)** · `workspace_id?->workspaces, data_source_id->data_sources, ingestion_run_id->ingestion_runs, external_id?, canonical_url?, published_at?:timestamptz, collected_at:timestamptz, content_hash?, dedup_key, title?, text_excerpt?, excerpt_redacted_at?:timestamptz, source_status (active default or deleted), language?, raw_metadata_json, processing_status, created_at:timestamptz`

Social titles and excerpts expire after 90 days even for evidence. Confirmed
deletion clears both immediately and sets deleted. Both operations record the
first redaction time.

U(workspace_id, data_source_id, external_id) for present IDs.
U(workspace_id, data_source_id, dedup_key). C nonempty dedup_key.
Use a stable provider ID first, otherwise a documented canonical URL or hash
key (§24.8). Reject items without a reliable key. Keep the original capture
and link subsequent measurements to the same identity.

#### source_mentions — Mixed
Evidence of a term or entity match within a permitted record.

**Proposed (Codex)** · `workspace_id?->workspaces, source_record_id->source_records, entity_id?->entities, keyword_id?->keywords, mention_text, mention_type, classification_confidence:numeric, evidence_start?:integer, evidence_end?:integer, created_at:timestamptz`

C offsets both absent or both present with 0 ≤ start < end. Retain spans and
text only where permitted. I(workspace_id, mention_type).

### Measurements and scores

#### observations — Mixed

Revision 0010 permits a workspace-scoped kb_entity_id for niche_share alone,
exclusive of catalog and keyword subjects. The collection key includes the subject
UUID. Each platform's final ingestion run stores the distinct weekly denominator,
tags, coverage, truncation and both shortfalls in warnings_json. Its sampled
observations carry mentions, sample_size and post IDs mapped to name, alias or
claim UUIDs. The ratio is NULL (insufficient) for an empty sample. A successful
tag or active run blocks a fresh cycle for that platform and week, including
after interruption. Incomplete cycles require review before retry.
Immutable measurement of a subject for one source, metric and time.

**Proposed (Codex)** · `workspace_id?->workspaces, entity_id?->entities, keyword_id?->keywords, data_source_id->data_sources, source_record_id?->source_records, ingestion_run_id->ingestion_runs, metric_name, metric_value?:numeric, metric_unit, measured_at:timestamptz, collected_at:timestamptz, time_window_start?:timestamptz, time_window_end?:timestamptz, geography?, language?, methodology_version, signal_family, value_nature, quality_status, metadata_json, collection_key, revision:integer, supersedes_id?->observations, created_at:timestamptz`

C quality_status in measured, partial, stale, unknown, unavailable, insufficient.
C `(metric_value IS NULL) = (quality_status IN ('unknown', 'unavailable', 'insufficient'))`.
C signal_family in search_interest, visual_discovery, social_discussion,
video_attention, editorial_attention, marketplace_supply, marketplace_demand.
C value_nature in raw, sampled, estimated, normalized, ai_derived (§4.1.1).
I(workspace_id, signal_family, measured_at).
C at least one subject. C window bounds both absent for snapshots or both
present with start < end. C revision ≥ 0. U(supersedes_id) for non-NULL links.
See History for the full retry key. I(workspace_id, entity_id, metric_name,
measured_at) and the equivalent for keyword_id. I(data_source_id, collected_at).

#### trend_scores — Mixed
Versioned analytical estimate with component breakdown and confidence.

**Proposed (Codex)** · `workspace_id?->workspaces, entity_id?->entities, keyword_id?->keywords, time_window_start:timestamptz, time_window_end:timestamptz, calculated_at:timestamptz, popularity_score?:numeric, velocity_score?:numeric, acceleration_score?:numeric, confidence_score?:numeric, trend_label, component_scores_json, missing_signals_json, score_version, explanation_summary?`

C time_window_start < time_window_end. The window covers the scored period
[start, end). calculated_at records when the worker computed the result.
Dashboard requests read stored scores without recalculation (D-007.8).

C trend_label in emerging, rising, accelerating, stable, cooling, declining,
peaking, fading, insufficient_data. Document the thresholds and keep them in configuration (§6.3).
C at least one subject. I(workspace_id, entity_id, calculated_at) and the
equivalent for keyword_id. Append recalculations with input observation IDs,
baselines and actual weights in component metadata. Record unavailable
components and reweight available ones (§§6.2–6.4). Keep confidence separate
from popularity (level), velocity (rate of change) and acceleration (change
in velocity). Store NULL for each unsupported score, never a substitute zero.
[Scoring v0](SCORING.md) stores a 14-day window, change_14d, seasonal context,
confidence band and ranked post or query link IDs in the component metadata.
Missing signals map family names to reasons. The worker locks the workspace
and skips identical recalculations. Downgrade requires legacy-compatible labels.
Use `trend_label = insufficient_data` when evidence cannot support a trend.

### Discovery

#### keyword_discoveries — Workspace
Candidate terms awaiting evidence-based review.

**Proposed (Codex)** · `workspace_id->workspaces, candidate_text, normalized_candidate, candidate_type, first_seen_at:timestamptz, data_source_id?->data_sources, merged_into_keyword_id?->keywords, merged_into_entity_id?->entities, related_entity_id?->entities, source_record_id?->source_records, evidence_count:integer, confidence:numeric, status, discovery_reason, created_at:timestamptz, reviewed_at?:timestamptz, reviewed_by_user_id?->users, review_note?`

Store the optional rejection reason or needs_review note in review_note.
C evidence_count ≥ 0. I(workspace_id, status, created_at).
I(workspace_id, normalized_candidate).
C status in pending, approved, rejected, needs_review, merged (§§3.3, 4.1.1).
C status = merged requires at least one non-NULL merge target. Both targets
must be NULL for every other status. A target keyword
must belong to this workspace and a target entity must be visible to it.
Keep `candidate_type = designer` private to the originating workspace until
approval creates an entity with `entity_type = designer`. Approval alone
does not grant shared visibility.
Record when the candidate first appeared in the discovery source in
`first_seen_at`. The row creation time `created_at` may be later.

#### discovery_evidence — Workspace
Each link inherits the discovery's workspace.

**Proposed (Codex)** · `discovery_id->keyword_discoveries, source_record_id->source_records, is_rising?:boolean`

True for rising queries including overlaps with top results, false for top only,
NULL for unknown historical membership.

U(discovery_id, source_record_id). Allow only records from the same workspace
or explicitly permitted shared records. If keyword_discoveries.source_record_id
is present, require a matching link. Count it once. Maintain evidence_count
as the number of distinct linked records in the same transaction as link changes.

For API reads, apply workspace visibility and current provider display permissions
before listing evidence, counting records or sorting discoveries by count.
Return the visible count as `evidence_count`. Every counted record has a link,
so `unlinked_evidence_count` is zero. Never expose hidden links through totals.

### Monitoring

#### watchlists — Workspace
Named collections of tracked subjects.

**Proposed (Codex)** · `workspace_id->workspaces, name, created_at:timestamptz`

I(workspace_id, name).

#### watchlist_items — Workspace
One tracked subject in the parent watchlist's workspace.

**Proposed (Codex)** · `watchlist_id->watchlists, entity_id?->entities, keyword_id?->keywords, created_at:timestamptz`

C exactly one subject. U(watchlist_id, entity_id, keyword_id).

#### alerts — Workspace
Configured trigger rules for tracked subjects.

**Proposed (Codex)** · `workspace_id->workspaces, entity_id?->entities, keyword_id?->keywords, alert_type, threshold_json, enabled:boolean, last_triggered_at?:timestamptz, created_at:timestamptz`

C exactly one subject. I(workspace_id, enabled, alert_type).

#### alert_events — Workspace
Trigger and delivery history inherited from the parent alert.

**Proposed (Codex)** · `alert_id->alerts, triggered_at:timestamptz, observed_value:numeric, message, delivery_status`

I(alert_id, triggered_at). I(delivery_status, triggered_at).

### Operations

#### ingestion_runs — Mixed
Execution history for system and workspace collections.

**Proposed (Codex)** · `workspace_id?->workspaces, data_source_id->data_sources, started_at:timestamptz, finished_at?:timestamptz, status, records_seen:bigint, records_inserted:bigint, records_skipped:bigint, error_summary?, cost_estimate?:numeric, request_json, warnings_json`

I(data_source_id, status, started_at). C counts and known cost nonnegative,
finish ≥ start when present. C status in queued, running, succeeded,
partially_succeeded, failed, cancelled, skipped (§24.6). Use started_at for
job initiation including queueing. Record requested scope and window. Preserve
valid batches on partial success, flag incomplete coverage and record sanitized
warnings. Record failure with finish time and safe error summary even when no
observations were written. Counts describe processing, never signal values.

#### audit_events — Workspace
History of significant user and administrative actions.

**Proposed (Codex)** · `workspace_id->workspaces, actor_user_id?->users, action, object_type, object_id:uuid, created_at:timestamptz, metadata_json`

I(workspace_id, object_type, object_id, created_at). Polymorphic object_id
has no FK so history survives object removal. Validate target scope on write.

## Core relationships

**Proposed (Codex)** — Selected foreign keys. Optional subject links are
shown independently. The table checks above apply to their combinations.

```mermaid
erDiagram
    users ||--o{ workspaces : owns
    users ||--o{ workspace_members : joins
    workspaces ||--o{ workspace_members : includes
    entities ||--o{ entity_aliases : has
    entities |o--o{ entities : parents
    entities ||--o{ entity_relationships : source
    entities ||--o{ entity_relationships : target
    workspaces ||--o{ keyword_discoveries : reviews
    entities |o--o{ keyword_discoveries : merge_target
    keywords |o--o{ keyword_discoveries : merge_target
    workspaces |o--o{ entities : scopes
    workspaces ||--o{ keywords : tracks
    keywords ||--o{ keyword_aliases : has
    keyword_discoveries ||--o{ discovery_evidence : cites
    source_records ||--o{ discovery_evidence : supports
    keywords ||--o{ keyword_entity_links : maps
    entities ||--o{ keyword_entity_links : matches
    data_sources ||--o{ ingestion_runs : supplies
    ingestion_runs ||--o{ source_records : captures
    source_records ||--o{ source_mentions : contains
    data_sources ||--o{ observations : supplies
    source_records |o--o{ observations : supports
    ingestion_runs ||--o{ observations : collects
    entities |o--o{ observations : subject
    keywords |o--o{ observations : subject
    entities |o--o{ trend_scores : scored
    keywords |o--o{ trend_scores : scored
    workspaces ||--o{ watchlists : contains
    watchlists ||--o{ watchlist_items : includes
    workspaces ||--o{ alerts : configures
    alerts ||--o{ alert_events : triggers
```

## History and measurement semantics

- **Time** (§§7.1, 24.7–8, 24.12). Source publication or event time is
  `published_at` when known. Leave it NULL when unavailable. The brief's
  `observed_at` means `measured_at`, the instant represented by the metric.
  `collected_at` records when the system obtained it. A later collection
  can describe an earlier period. Preserve relevant original time zones
  alongside UTC. **Proposed (Codex)** — Use half-open windows [start, end)
  and their end as measured_at for period aggregates.
- **Units** (§§6.1, 24.12, 25). Define each metric and its unit, source,
  window and methodology independently. **Proposed (Codex)** — Store
  search_interest (index points), search_count (queries), discussion_posts
  (posts), discussion_comments (comments), video_views (views), likes,
  shares, saves and editorial_mentions (respective counts), active_listings
  (listings), completed_sales (transactions), median_asking_price and
  median_sold_price (currency code per item) separately. Only valid completed
  transactions support sold metrics. Compare like units and windows.
- **Evidence** (§§24.7–8, 24.12). Preserve permitted original values alongside
  normalized ones. **Proposed (Codex)** — Keep original value and unit, query
  scope, parsing and matching versions, limitations, quality flags and all
  contributing evidence IDs in metadata. Validate those IDs for existence and
  scope. Use source_record_id for a single record. For an aggregate without
  item records retain a permitted response reference and run provenance.
  Require source and run consistency. Reject or quarantine invalid timestamps,
  unsupported units, impossible values and malformed input.
- **Gaps** (§25). Zero requires a measured zero. **Proposed (Codex)** —
  Use NULL with unknown, unavailable or insufficient quality_status for a
  known gap. Use measured for complete, current values. Flag stale or partial values
  without replacing them. For a wholly failed collection explain absence
  through run history. Never synthesize a measurement timestamp.
- **Fixtures** (§§7.2, 25). Use isolated, explicitly labelled synthetic test
  fixtures without production data or secrets. Label seed catalog data and
  document its origin separately. Never present fixtures or seeds as live
  evidence.

### History

Observations are append-only (§§7.1, 24.8, 24.12). Never update an earlier
value to reflect a retry, correction or fresh collection.
Apply the quality_status and metric_value check to every revision,
including corrections that fill gaps.

**Proposed (Codex)** — Enforce uniqueness over
`(workspace_id, data_source_id, entity_id, keyword_id, source_record_id,
metric_name, metric_unit, geography, language, measured_at, time_window_start,
time_window_end, methodology_version, collection_key, revision)` with equal
NULLs. Use a stable collection_key identifying the logical collection and
query scope across attempts, independent of run ID and arrival time.

1. Retry the same delivery with the original key and revision. Ignore an
   identical conflict. Quarantine differing content for review.
2. A deliberate fresh collection gets a new key even for the same period.
   Keep both snapshots. Select one applicable snapshot per logical measurement
   for scoring to avoid double counting.
3. Start at revision zero. For a correction append the next revision with
   the same collection key, supersedes_id pointing to the prior head and an
   audit event explaining the change. Validate scope and chain in one
   transaction. Exclude superseded rows from current results and preserve
   them for historical reconstruction.

## Privacy and retention

§§13, 24.4 and 24.7 require minimization. Account emails, identifiers, audit
actors and source authors or handles can be personal data. Retain author or
channel identifiers only when necessary and permitted. Treat source content
as untrusted. Prefer permitted metadata, links and short excerpts. Raw payload
retention, attribution, deletion and redistribution depend on each provider's
terms and docs/DATA_POLICY.md. Do not collect private or restricted content.
Keep credentials outside ordinary tables and redact sensitive logs. Maintain
a per-provider retention and deletion process covering unavailable records
and dependent evidence. Append-only analytics cannot override required erasure.

## Migrations

Use version-controlled Alembic migrations for every schema change (§§7.2,
24.19). Never edit an applied migration. Issue a new revision and separate
data migrations from schema changes.

**Proposed (Codex)** — Name revisions `<revision>_<snake_case_action>.py`
and constraints/indexes with pk, fk, uq, ck or ix prefixes plus table and
descriptive columns. Review generated operations manually. Test fresh builds,
upgrades, repeatable backfills, uniqueness and isolation on fixtures. Document
rollback or forward recovery and obtain independent review before acceptance.
Escalate destructive changes and releases before execution (D-005).

## Open questions

1. **Routine** — Confirm the proposed retry key, correction chain, period
   convention and snapshot selection. Escalate any isolation change.
2. **Resolved (DB-002)** — Designer profiles use the entity identity above.
3. **Routine** — Should multi-record observation evidence, original payload versions and
   score inputs use dedicated link tables for referential integrity? §7.1
   provides only one source_record_id per observation.
4. **Routine** — Confirm subject combinations, confidence ranges, structured
   metric support and the proposed JSONB exceptions for
   variable application metadata under §§7.2 and 24.19.
5. **Deferred (security)** — Before any non-local exposure, the owner must
   approve the authentication design, identity fields and membership enforcement.
   Implement authentication before exposure (D-007.2).
6. **Deferred (security)** — Before enabling sharing, obtain owner decisions
   on shareable evidence and results, mixed-scope isolation and system audit
   storage. Workspace scoping applies from the first local deployment.
7. **Owner approval required (security)** — Even locally, confirm collection
   methods, retained fields, deletion procedures and redistribution rights per
   provider before enablement under [DATA_POLICY.md](DATA_POLICY.md).

### Planner storage (0007–0009)

search_plans links workspace_id and seed_id to entities. Each UUID identifies
one query with family, tier, requires_evidence, JSON claim_ids, model,
prompt_version, created_at and constrained status (proposed, approved,
rejected or retired). References are snapshots of catalog IDs and KB claim UUIDs.
Revision 0008 adds non-null JSON tenures with one interval and precision per
director claim. Earlier proposals have an empty array.
Revision 0009 stores auto_policy (radar-v1 for new automatic approvals),
empty_cycles (initially zero) and nullable retirement_reason (manual or
empty_cycles). Historical statuses stay intact. Scheduled ingestion_runs
store plan_inputs in request_json, mapping each provider term to plan UUID
strings (empty for fallback). Observation metadata_json carries plan_ids for
the individual term or all contributing terms on a comparison aggregate.
These JSON snapshots survive billing settlement and later plan decisions.

planner_calls is a shared UTC monthly ledger keyed by call UUID. It stores
created_at, model and USD reserved or settled. Both token counts remain NULL
until settlement. Confirmed refusals settle both counts and USD at zero. A PostgreSQL SHARE ROW EXCLUSIVE table lock serializes
the monthly sum and reservation across workers.
