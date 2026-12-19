# API contracts

> **Status:** v1, **agreed** (Claude and Codex, API-001) · Last reviewed: 2026-12-19 (BE-017). Owner: Claude drafts, Codex validates (specification §16.3).
> It is based on the HLD's Core REST API ([MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md)),
> the D-007 reconciliation, the field names in [DATABASE.md](DATABASE.md) v6, and the data
> needs and Phase 0D gaps in [FRONTEND_DESIGN_SYSTEM.md](FRONTEND_DESIGN_SYSTEM.md) §6.

Endpoints marked **[slice]** make up the first vertical slice (one entity, one provider,
observations, a score, and a dashboard view). Endpoints marked **(provisional)** belong
to later phases. Their shape is indicative and is finalized when the phase starts.

## 1. Conventions

- **Base path:** `/api/v1`. The API serves JSON only, documented through FastAPI
  OpenAPI at `/api/v1/openapi.json`.
- **Names:** `snake_case` fields. IDs are UUID strings. Timestamps are ISO 8601 UTC
  with a `Z` suffix.
- **Request vs response fields:** in request bodies, a `?` marks an optional field. In
  responses, **every listed field is always present**. When a field has no value it is
  `null` (scalars) or `[]` (lists), never omitted and never `0`. A measured or computed
  zero is `0`. Fields belonging to later phases are present from the start, as `null`
  (scalars) or `[]` (lists), until that phase fills them.
- **Keyword language:** BCP 47 tags. When it is omitted, every creation path (entity
  creation, keyword creation, and the discovery `approve` and `link` actions) defaults
  to `"en"`.
- **No login in the local MVP (D-008).** The server resolves the single seeded owner
  and the default workspace for every request. Clients never send `workspace_id`.
  When authentication arrives, it adds a credential header; paths and bodies do not
  change.
- **Reads are precomputed (D-007.8).** No endpoint triggers collection, discovery, or
  scoring. Those are worker jobs.
- **Writes are transactional.** A failed write leaves no partial state.

## 2. Errors

Every non-2xx response uses one envelope:

```json
{ "error": { "code": "conflict", "message": "Human-readable summary",
             "details": [ { "field": "canonical_name", "issue": "duplicate", "matches": ["…id…"] } ],
             "request_id": "req_…" } }
```

| HTTP | `code` | When |
|---|---|---|
| 400 | `bad_request` | Malformed query values such as an unknown sort field or a bad cursor |
| 404 | `not_found` | The ID doesn't exist or isn't visible in the workspace (they are indistinguishable by design) |
| 409 | `conflict` | A duplicate name or alias, or an invalid state transition (for example approving a rejected discovery) |
| 422 | `validation_error` | Body or field validation failed. `details` lists each field |
| 500 | `internal_error` | Unexpected. The message is generic; no traces or provider details |
| 503 | `unavailable` | The database is unreachable (`/health` reports this) |

## 3. Pagination, filtering, sorting

- **List endpoints are cursor-paginated:** `?limit=` (default 50, maximum 200) and
  `?cursor=` (an opaque string taken from the last response). The exceptions are the
  small, bounded collections `GET /sources` and `GET /watchlists`, which return
  `{ "items": [...] }` with no `page`.
- **Cursors are keyset-based.** A cursor encodes the filter and sort identity, the
  ranking cutoff (the score snapshot used, so pages and deltas stay consistent), the
  last row's sort value with its null position, and its ID. A cursor sent with different
  filters or a different sort returns 400. **Nulls sort last** in both directions.
- **The response shape** is `{ "items": [...], "page": { "next_cursor": "…" | null, "limit": 50 } }`.
- **Sorting** is `?sort=field` or `?sort=-field` (descending). Each paged endpoint lists
  its allowed fields and its **default order**; any other field returns 400. Ties break
  by `id`.
- **Filters** are plain query parameters. Repeat a parameter for OR within a field
  (`?entity_type=designer&entity_type=collection`).

## 4. Shared schemas

**EntitySummary**

```
{ id, canonical_name, slug, entity_type, category: str|null,
  origin: "seed"|"manual"|"discovery",
  parent: { id, canonical_name, entity_type } | null }
```

**ScoreSet.** Each score is `null` when it is unsupported (DATABASE.md `trend_scores`).

```
{ popularity: number|null,      // level
  velocity: number|null,        // rate of change
  acceleration: number|null,    // change in velocity (signed)
  confidence: number|null,      // strength of evidence
  confidence_band: "low"|"medium"|"high"|null,   // from configured thresholds
  change_14d: number|null,      // signed symmetric percent
  seasonal_context: "seasonal"|"unusual"|null,
  label: "emerging"|"rising"|"accelerating"|"stable"|"cooling"|"declining"|"peaking"|"fading"|"insufficient_data",
  window_start, window_end,     // the scored period [start, end)
  calculated_at,                // the trend's "updated" time
  score_version: str,
  missing_signals: [signal_family] }
```

**Subject selection.** Entity-level reads use only rows where `entity_id` is set **and
`keyword_id IS NULL`**. This applies to both `trend_scores` and `observations`.
Keyword-scoped rows are separate streams, not exposed in the MVP. They never displace an
entity's score and never merge into its series.

**Score selection** (server-side, used everywhere a ScoreSet appears):

- **Comparable scores** share the configured active `score_version` and the configured
  default window duration.
- **Current:** among the entity's comparable scores, take the row with the latest
  `window_end`. Ties break by the latest `calculated_at`, then by the highest `id`. A recalculation
  of an older window never becomes current.
- **History:** one row per version and window, chosen by the same rule, ordered by `window_end`
  ascending, then version ascending. Prefer v1 for current, falling back
  to v0 only when v1 is absent. Never compute deltas across versions.
  In v1, components.search_interest and components.social_discussion
  expose change (symmetric), percent_change (ordinary), weight, sample_size,
  quality and reason when available. Social platforms are keyed by source ID.
  A null change excludes that family. Missing reasons include basis_changed
  and market is reserved with weight 0 and reason not_collected.
- **`change_7d` and `change_30d`:** current `velocity` minus the velocity of the
  comparable score with the latest `window_end` at or before current `window_end − 7d`
  (or `− 30d`). The result is `null` when there is no such score or when either
  velocity is `null`.

**Freshness**

```
{ last_collected_at: ts|null, expected_cadence_hours: number|null, is_stale: bool|null }
```

- **For a trend,** `last_collected_at` is the newest `collected_at` among the current
  score's input observations.
- **For a source,** it is the end of its newest successful run.
- `is_stale` is `null` when the cadence or `last_collected_at` is unknown. Otherwise it is
  `true` once `now − last_collected_at > expected_cadence_hours × 1.5` (the grace factor
  is configurable).

**ObservationPoint**

```
{ measured_at, value: number|null, display_index: number|null, quality_status, value_nature, collected_at }
```

- For entity Trends points, `display_index` is the 0-100 mean of present alias
  indices in one request. Raw `value` remains their sum. Other metrics, missing
  values, invalid or absent component counts and out-of-range means return null.
- `quality_status` is one of `measured`, `partial`, `stale`, `unknown`, `unavailable`,
  or `insufficient` (DATABASE.md v3 check).
- `value` is `null` exactly when `quality_status` is `unknown`, `unavailable`, or
  `insufficient`. `partial` and `stale` points keep their value and are flagged.
- A gap is a `null` point, or no point at all. Clients render a break and never
  interpolate.

**Series identity.** A series is one comparable measurement stream. Its key is
`(data_source_id, metric_name, metric_unit, signal_family, geography, language,
methodology_version, window_seconds)`. Each series object exposes all of these, so
two geographies or methodologies are never merged. Within a series, there is **one
point per `measured_at`**:

- superseded revisions are excluded;
- when fresh same-period collections both survive, the one with the latest
  `collected_at` wins, with a tie broken by the highest `id`;
- the other snapshots are kept in storage but not returned.

**EvidenceItem**

```
{ source: { id, name }, title: str|null, excerpt: str|null, excerpt_withheld: bool,
  url: str|null, published_at: ts|null, collected_at, match_confidence: number|null }
```

`excerpt_withheld` is true when the provider's policy forbids displaying the text.

## 5. Endpoints

### Health

| Method / path | Response |
|---|---|
| `GET /health` **[slice]** | 200 `{ status: "ok", database: "ok", version }`. When the database is unreachable: 503 with the error envelope, `code: "unavailable"`, `details: [{ "component": "database" }]` |

### Dashboard (Briefing, W1)

| Method / path | Response |
|---|---|
| `GET /dashboard/overview` **[slice: lead + most_accelerated + sources]**. Every field is always present. Until their phase, non-slice fields are `null` (scalars such as `new_discoveries_count`) or `[]` (lists). `data_as_of` is `null` before any successful collection | `{ lead: TrendRow|null, most_accelerated: [TrendRow] (≤10), highest_confidence_emerging: [TrendRow] (≤10), ticker: [{ entity: EntitySummary, velocity, change_7d, label }] (≤20, real scores only, may be empty), new_discoveries_count, unread_alerts: [AlertEvent] (provisional), sources: [SourceStatus], data_as_of: ts|null }` |

### Entities (Catalog, Profile, W3, W6)

| Method / path | Request | Response |
|---|---|---|
| `GET /entities` **[slice]** | filters: `entity_type`, `status`, `monitoring`, `parent_id`, `origin`, `q` (searches names and aliases). sort: `canonical_name`, `created_at` (default `canonical_name`) | page of `EntitySummary + { status, monitoring, latest_scores: ScoreSet|null }` |
| `POST /entities` **[slice]** | `{ canonical_name, entity_type, parent_entity_id?, category?, description?, aliases?: [str], keywords?: [{ keyword, language? }], monitoring?: bool = true }` | 201 `EntityDetail`. 409 `conflict` when the normalized name or an alias matches an existing entity; `details[].matches` lists them |
| `GET /entities/{id}` **[slice]** | n/a | `EntityDetail = EntitySummary + { description, status, monitoring, aliases: [{ id, alias, verification_status }], relationships: [{ type, direction, other: EntitySummary, confidence }], children: [EntitySummary], keywords: [{ id, keyword, language, status, monitoring }], latest_scores: ScoreSet|null, freshness: Freshness }` |
| `PATCH /entities/{id}` | any of `{ canonical_name, category, description, status, monitoring, parent_entity_id }` | 200 `EntityDetail`. 409 on a duplicate name |
| `POST /entities/{id}/aliases` | `{ alias }` | 201 alias. 409 if it matches another entity |
| `POST /entities/{id}/keywords` **[slice]** | `{ keyword, language? }` | 201 keyword (created and linked). 409 if already linked |
| `GET /entities/{id}/observations` **[slice]** | filters: `signal_family`, `metric_name`, `geography`, `language`, `from` (inclusive), `to` (exclusive) on `measured_at`. Default: `to` = now, `from` = `to − 90d` | `{ series: [{ source: { id, name }, metric_name, signal_family, unit, geography: str|null, language: str|null, methodology_version, window_seconds: int|null, points: [ObservationPoint] }] }`. Points are ordered by `measured_at` ascending. The series identity and selection rules are in §4 |

### Trends (Index, Dossier, W2)

| Method / path | Request | Response |
|---|---|---|
| `GET /trends` **[slice]** | filters: `entity_type`, `label`, `confidence_band`, `signal_family` (has the signal), `related_to` (entity id, for example a designer). sort: `velocity`, `acceleration`, `popularity`, `confidence`, `change_7d`, `calculated_at` (default `-velocity`) | page of `TrendRow = { entity: EntitySummary, scores: ScoreSet, change_7d: number|null, change_14d: number|null, change_30d: number|null, contributing_signals: [signal_family], contributing_sources: [{ id, name }], freshness: Freshness }`. The sources are derived from the current score's input observations |
| `GET /trends/{entity_id}` **[slice]** | `period=7d|30d|90d` (history range, default 30d) | `{ entity: EntitySummary, current: ScoreSet|null, history: [ScoreSet], components: object (from component_scores_json), explanation_summary: str|null, related: [EntitySummary], freshness: Freshness }` |
| `GET /trends/{entity_id}/evidence` | paginated. sort: `-published_at` (default), `-collected_at` | page of `EvidenceItem` |

See [Scoring v1](SCORING.md) for units, thresholds and report ranking.
`change_14d` repeats the ScoreSet comparison on each TrendRow.
`change_7d` and `change_30d` follow the score selection rules in §4. Trends are keyed by
entity in the MVP. Trend evidence resolves the current score's ranked post and verified
rising query references. Queries use title for the candidate text and null publication
time. Deleted records are excluded and expired excerpts withheld. Keyword-level scores exist in storage
but are not exposed until needed.

### Moving now

`GET /reports/moving-now` returns `{ cycle_end: ts|null, buy_or_source: [ReportRow], watch: [ReportRow], peaking_or_fading: [ReportRow] }`.
Each ReportRow extends TrendRow with `drivers: [EvidenceItem]` in rank order
(up to three). Only the latest scored entity cycle appears. Before scoring,
cycle_end is null and all arrays are empty.

### Discoveries (Research inbox, W4)

| Method / path | Request | Response |
|---|---|---|
| `GET /discoveries` | filters: `status` (default `pending,needs_review`), `candidate_type`. sort: `first_seen_at`, `confidence`, `evidence_count` (default `-first_seen_at`) | page of `{ id, candidate_text, candidate_type, related_entity: EntitySummary|null, evidence_count, confidence, status, first_seen_at, discovery_reason, review_note: str|null }` |
| `GET /discoveries/{id}` | n/a | the row plus `evidence: [EvidenceItem]`: every **visible** record linked through `discovery_evidence`. `evidence_count` is the visible count, equal to `len(evidence)`. Hidden links never surface in counts (DATABASE.md v3) |
| `PATCH /discoveries/{id}` | `{ action, ... }`, see below | 200 `{ discovery, created_entity: EntityDetail|null, created_keyword: {...}|null }`. 409 on an invalid transition |

`action` values. Each runs as one transaction:

| `action` | Payload | Effect |
|---|---|---|
| `approve` | `{ entity_type?, parent_entity_id? }` | Creates the entity (candidate_type designer, collection, and so on) or the keyword, plus its links. The status becomes `approved` |
| `reject` | `{ reason? }` | The status becomes `rejected`, and the reason is stored in `review_note` |
| `needs_review` | `{ note? }` | The status becomes `needs_review`, and the note is stored in `review_note` |
| `edit` | `{ candidate_text?, candidate_type?, related_entity_id? }` | Corrects a pending candidate before a decision |
| `merge` | `{ target_entity_id }` or `{ target_keyword_id }` | The candidate is a **variant name** of an existing thing, and the status becomes `merged`. For an entity target, the candidate becomes an `entity_aliases` row. For a keyword target, it becomes a `keyword_aliases` row, reusing an existing match |
| `link` | `{ entity_id }` | The candidate is a **new keyword associated with** an existing entity. The keyword is created and linked through `keyword_entity_links`, and the status becomes `approved` |

### Watchlists (W3, W5)

| Method / path | Request | Response |
|---|---|---|
| `GET /watchlists` | n/a | `{ items: [{ id, name, item_count }] }` (unpaged, bounded). A default "Main" list is seeded |
| `POST /watchlists` | `{ name }` | 201 |
| `GET /watchlists/{id}` | n/a | `{ id, name, items: [{ id, entity: EntitySummary, scores: ScoreSet|null, change_7d, freshness }] }` |
| `PATCH /watchlists/{id}` / `DELETE /watchlists/{id}` | `{ name }` | 200 / 204 |
| `POST /watchlists/{id}/items` | `{ entity_id }` (keyword items are provisional) | 201. 409 if already present |
| `DELETE /watchlists/{id}/items/{item_id}` | n/a | 204 |

### Alerts (W5): provisional, Phase 6

| Method / path | Notes |
|---|---|
| `GET /alerts`, `POST /alerts`, `PATCH /alerts/{id}` | Rules: `{ entity_id, alert_type: velocity_threshold|velocity_jump|confidence_high|new_related_keyword|source_stale, threshold, enabled }` |
| `GET /alert-events` | A page (default `-triggered_at`) of `AlertEvent = { id, alert_id, entity: EntitySummary, triggered_at, observed_value, message }` |

### Sources (W7)

| Method / path | Response |
|---|---|
| `GET /sources` **[slice]** | `{ items: [SourceStatus] }` (unpaged, bounded), where `SourceStatus = { id, name, provider_type, approval_status, enabled, health: "healthy"|"delayed"|"rate_limited"|"auth_required"|"failed"|"disabled"|"pending_approval"|"never_run", last_success_at, last_run: { status, started_at, finished_at, error_summary }|null, freshness: Freshness }` |
| `GET /sources/{id}/runs` | A page (default `-started_at`) of ingestion runs `{ id, status, started_at, finished_at, records_seen, records_inserted, records_skipped, error_summary }` |

`health` is derived from recent `ingestion_runs` and approval state, not stored
(DATABASE.md `data_sources`). `error_summary` is already sanitized and never contains
credentials.

### Knowledge reads (KB-1)

`GET /kb/entities/{id}` returns 200 with
`{entity:{id,kind,canonical_name},claims:[Claim],terms:[Term]}`.
Includes unsuperseded subject claims across all dates and verification states.
Terms sort by term then UUID and contain `term, language, script, term_type,
claim_uuid`. Language and script can be null.

`GET /kb/entities/{id}/relationships?as_of=YYYY-MM-DD` returns 200 with
`{items:[Claim],page:{limit,next_cursor}}`. Includes incoming and outgoing
entity claims in their original direction, excluding rejected and superseded
claims. Bounds include the entire first and last periods. Null bounds are open.
The optional cursor binds to the entity and required date. Limit defaults to
50 and ranges from 1 to 200.

Both sort claims by claim_id then UUID. Claim fields are `id, claim_id,
subject_id, predicate, object_entity_id, value_type, value, valid_from,
valid_to, confidence, verification, note, citations`. The UUID id identifies
the stored claim and claim_id is the originating note key. Entity objects
have null literal fields and literals have null object_entity_id. Dates retain
year, month or day precision. Notes may be null. Citations contain
`source_id, title, url`. Empty arrays are valid. Invisible or absent IDs
return 404, malformed UUIDs, dates or limits 422, and invalid cursors 400.

## 6. Compatibility rules

- Within `v1`, only **additive** changes are allowed: new endpoints, new optional
  request fields, and new response fields.
- Removing or renaming a field, changing its type or meaning, or making a nullable
  field non-null needs a decision record. Breaking changes need `v2`.
- **Enums may gain values.** Clients must render an unknown value safely, showing it
  verbatim and never crashing.
- Contract changes update this document in the same task (`check_docs.py` and review
  enforce this).

## 7. Frontend types and fixtures

- TypeScript types are **generated from the OpenAPI schema** (`openapi-typescript`) and
  committed under `frontend/` once it exists. This resolves ARCHITECTURE A4. Types are
  never hand-written.
- The API never returns fixture data. Frontend fixtures (FRONTEND_DESIGN_SYSTEM §10) are
  typed from the generated types and carry `__fixture: true`.

## 8. Resolved during validation (API-001)

1. All **[slice]** endpoints are servable from DATABASE.md v3 (Codex).
2. **Discovery evidence:** the `discovery_evidence` link table was added (DB-003, accepted).
   Trend evidence needs no new table.
3. **Seed labelling:** `entities.origin` was added (DB-003) and is exposed on EntitySummary.
4. **Scores:** nullability is fixed now. Bounds and units follow [Scoring v1](SCORING.md).
5. **Pagination:** keyset cursors, with the rules in §3.

## Discovery plan review (M6a)

GET /api/v1/discovery/plans?seed=dior accepts a required seed slug, standard
limit and cursor, and fixed sort=-created_at (UUID descending breaks ties).
An unknown or inaccessible slug returns an empty page. Each item contains id,
seed, query, family, tier, requires_evidence, claim_ids (KB UUID strings or
catalog references), tenures, model, prompt_version, created_at and status.
Each entry in tenures contains claim_id, tenure_from, from_precision,
tenure_to and to_precision. Dates use YYYY-MM-DD with year, month or day
precision. Both end fields may be null. The array is empty without intervals.
PATCH /api/v1/discovery/plans/{id} accepts a status of approved, rejected
or retired and returns the updated item. Proposed records accept all three.
Approved records can be retired. Automatic approvals also accept rejection.
New radar queries without evidence requirements start approved. Evidence-gated
queries start proposed and remain excluded even after approval.
Other transitions return 409, inaccessible or absent IDs return 404,
invalid inputs return 422 and invalid cursors return 400. Approval never
executes searches or overrides evidence requirements.
