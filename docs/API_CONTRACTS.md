# API contracts

> **Status:** v1 draft, for Codex validation · Last reviewed: 2026-12-14 (API-001). Owner: Claude drafts, Codex validates (specification §16.3).
> It is based on the HLD's Core REST API ([MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md)),
> the D-007 reconciliation, the field names in [DATABASE.md](DATABASE.md) v2, and the data
> needs and Phase 0D gaps in [FRONTEND_DESIGN_SYSTEM.md](FRONTEND_DESIGN_SYSTEM.md) §6.

Endpoints marked **[slice]** make up the first vertical slice (one entity, one provider,
observations, a score, and a dashboard view). Endpoints marked **(provisional)** belong
to later phases. Their shape is indicative and is finalized when the phase starts.

## 1. Conventions

- **Base path:** `/api/v1`. The API serves JSON only, documented through FastAPI
  OpenAPI at `/api/v1/openapi.json`.
- **Names:** `snake_case` fields. IDs are UUID strings. Timestamps are ISO 8601 UTC
  with a `Z` suffix.
- **Absent values:** a field the contract lists is always present. When it has no
  value it is `null`, never omitted and never `0`. A measured zero is `0`.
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
  `?cursor=` (an opaque string taken from the last response).
- **The response shape** is `{ "items": [...], "page": { "next_cursor": "…" | null, "limit": 50 } }`.
- **Sorting** is `?sort=field` or `?sort=-field` (descending). Each endpoint lists the
  fields it allows; any other field returns 400.
- **Filters** are plain query parameters. Repeat a parameter for OR within a field
  (`?entity_type=designer&entity_type=collection`).

## 4. Shared schemas

**EntitySummary**

```
{ id, canonical_name, slug, entity_type, category: str|null,
  parent: { id, canonical_name, entity_type } | null }
```

**ScoreSet.** Each score is `null` when it is unsupported (DATABASE.md `trend_scores`).

```
{ popularity: number|null,      // 0–100, current level            (proposal; finalized in the Phase 4 scoring spec)
  velocity: number|null,        // 0–100, rate of change (spec §6.2)
  acceleration: number|null,    // signed, velocity points vs the previous window
  confidence: number|null,      // 0–1
  confidence_band: "low"|"medium"|"high"|null,   // derived from configured thresholds
  label: "emerging"|"rising"|"accelerating"|"stable"|"cooling"|"declining"|"insufficient_data",
  window_start, window_end,     // the scored period [start, end)
  calculated_at,                // the trend's "updated" time
  score_version: str,
  missing_signals: [signal_family] }
```

**Freshness**

```
{ last_collected_at: ts|null, expected_cadence_hours: number|null, is_stale: bool }
```

**ObservationPoint**

```
{ measured_at, value: number|null, quality_status, value_nature, collected_at }
```

A gap is a point with `value: null` and its `quality_status`, or no point at all.
Clients render a break and never interpolate.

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
| `GET /health` **[slice]** | `{ status: "ok"|"degraded", database: "ok"|"unavailable", version }` |

### Dashboard (Briefing, W1)

| Method / path | Response |
|---|---|
| `GET /dashboard/overview` **[slice: lead + most_accelerated + sources only]** | `{ lead: TrendRow|null, most_accelerated: [TrendRow] (≤10), highest_confidence_emerging: [TrendRow] (≤10), ticker: [{ entity: EntitySummary, velocity, change_7d, label }] (≤20, real scores only, may be empty), new_discoveries_count, unread_alerts: [AlertEvent] (provisional), sources: [SourceStatus], data_as_of: ts|null }` |

### Entities (Catalog, Profile, W3, W6)

| Method / path | Request | Response |
|---|---|---|
| `GET /entities` **[slice]** | filters: `entity_type`, `status`, `monitoring`, `parent_id`, `q` (searches names and aliases). sort: `canonical_name`, `created_at` | page of `EntitySummary + { status, monitoring, latest_scores: ScoreSet|null }` |
| `POST /entities` **[slice]** | `{ canonical_name, entity_type, parent_entity_id?, category?, description?, aliases?: [str], keywords?: [{ keyword, language? }], monitoring?: bool = true }` | 201 `EntityDetail`. 409 `conflict` when the normalized name or an alias matches an existing entity; `details[].matches` lists them |
| `GET /entities/{id}` **[slice]** | n/a | `EntityDetail = EntitySummary + { description, status, monitoring, aliases: [{ id, alias, verification_status }], relationships: [{ type, direction, other: EntitySummary, confidence }], children: [EntitySummary], keywords: [{ id, keyword, language, status, monitoring }], latest_scores: ScoreSet|null, freshness: Freshness }` |
| `PATCH /entities/{id}` | any of `{ canonical_name, category, description, status, monitoring, parent_entity_id }` | 200 `EntityDetail`. 409 on a duplicate name |
| `POST /entities/{id}/aliases` | `{ alias }` | 201 alias. 409 if it matches another entity |
| `POST /entities/{id}/keywords` **[slice]** | `{ keyword, language? }` | 201 keyword (created and linked). 409 if already linked |
| `GET /entities/{id}/observations` **[slice]** | filters: `signal_family`, `metric_name`, `from`, `to` (default: the last 90 days) | `{ series: [{ metric_name, signal_family, unit, source: { id, name }, points: [ObservationPoint] }] }`. Only current revisions are returned; superseded rows are hidden (DATABASE.md History) |

### Trends (Index, Dossier, W2)

| Method / path | Request | Response |
|---|---|---|
| `GET /trends` **[slice]** | filters: `entity_type`, `label`, `confidence_band`, `signal_family` (has the signal), `related_to` (entity id, for example a designer). sort: `velocity`, `acceleration`, `popularity`, `confidence`, `change_7d`, `calculated_at` (default `-velocity`) | page of `TrendRow = { entity: EntitySummary, scores: ScoreSet, change_7d: number|null, change_30d: number|null, contributing_signals: [signal_family], freshness: Freshness }` |
| `GET /trends/{entity_id}` **[slice]** | `period=7d|30d|90d` (history range, default 90d) | `{ entity: EntitySummary, current: ScoreSet|null, history: [ScoreSet], components: object (from component_scores_json), explanation_summary: str|null, related: [EntitySummary], freshness: Freshness }` |
| `GET /trends/{entity_id}/evidence` | paginated. sort: `-published_at` (default), `-collected_at` | page of `EvidenceItem` |

`change_7d` and `change_30d` are the server-derived change in `velocity` against the
stored score whose window ended 7 or 30 days earlier. They are `null` when there is no
such score. Trends are keyed by entity in the MVP. Keyword-level scores exist in storage
but are not exposed until needed.

### Discoveries (Research inbox, W4)

| Method / path | Request | Response |
|---|---|---|
| `GET /discoveries` | filters: `status` (default `pending,needs_review`), `candidate_type`. sort: `-first_seen_at`, `-confidence`, `-evidence_count` | page of `{ id, candidate_text, candidate_type, related_entity: EntitySummary|null, evidence_count, confidence, status, first_seen_at, discovery_reason }` |
| `GET /discoveries/{id}` | n/a | the row plus `evidence: [EvidenceItem]` and `unlinked_evidence_count` |
| `PATCH /discoveries/{id}` | `{ action, ... }`, see below | 200 `{ discovery, created_entity?: EntityDetail, created_keyword?: {...} }`. 409 on an invalid transition |

`action` values. Each runs as one transaction:

| `action` | Payload | Effect |
|---|---|---|
| `approve` | `{ entity_type?, parent_entity_id? }` | Creates the entity (candidate_type designer, collection, and so on) or the keyword, plus its links. The status becomes `approved` |
| `reject` | `{ reason? }` | The status becomes `rejected` |
| `needs_review` | `{ note? }` | The status becomes `needs_review` |
| `edit` | `{ candidate_text?, candidate_type?, related_entity_id? }` | Corrects a pending candidate before a decision |
| `merge` | `{ target_entity_id }` or `{ target_keyword_id }` | The candidate is a **variant name** of an existing thing. It is added as an alias or keyword variant, and the status becomes `merged` |
| `link` | `{ entity_id }` | The candidate is a **new keyword associated with** an existing entity. The keyword is created and linked through `keyword_entity_links`, and the status becomes `approved` |

### Watchlists (W3, W5)

| Method / path | Request | Response |
|---|---|---|
| `GET /watchlists` | n/a | `[{ id, name, item_count }]`. A default "Main" list is seeded |
| `POST /watchlists` | `{ name }` | 201 |
| `GET /watchlists/{id}` | n/a | `{ id, name, items: [{ id, entity: EntitySummary, scores: ScoreSet|null, change_7d, freshness }] }` |
| `PATCH /watchlists/{id}` / `DELETE /watchlists/{id}` | `{ name }` | 200 / 204 |
| `POST /watchlists/{id}/items` | `{ entity_id }` (keyword items are provisional) | 201. 409 if already present |
| `DELETE /watchlists/{id}/items/{item_id}` | n/a | 204 |

### Alerts (W5): provisional, Phase 6

| Method / path | Notes |
|---|---|
| `GET /alerts`, `POST /alerts`, `PATCH /alerts/{id}` | Rules: `{ entity_id, alert_type: velocity_threshold|velocity_jump|confidence_high|new_related_keyword|source_stale, threshold, enabled }` |
| `GET /alert-events` | A page of `AlertEvent = { id, alert_id, entity: EntitySummary, triggered_at, observed_value, message }` |

### Sources (W7)

| Method / path | Response |
|---|---|
| `GET /sources` **[slice]** | `[SourceStatus = { id, name, provider_type, approval_status, enabled, health: "healthy"|"delayed"|"rate_limited"|"auth_required"|"failed"|"disabled"|"pending_approval"|"never_run", last_success_at, last_run: { status, started_at, finished_at, error_summary }|null, freshness: Freshness }]` |
| `GET /sources/{id}/runs` | A page of ingestion runs `{ id, status, started_at, finished_at, records_seen, records_inserted, records_skipped, error_summary }` |

`health` is derived from recent `ingestion_runs` and approval state, not stored
(DATABASE.md `data_sources`). `error_summary` is already sanitized and never contains
credentials.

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

## 8. Open questions for Codex validation

1. Can every **[slice]** response be served from DATABASE.md v2 without new tables?
2. Do discovery evidence lists (`evidence[]`, `unlinked_evidence_count`) and trend
   evidence need the `discovery_evidence` link table flagged in FRONTEND_DESIGN_SYSTEM §6?
   Claude recommends adding it via a DB task.
3. Seed labelling: should catalog entities carry an `origin` (`seed`, `manual`,
   `discovery`), so seed data is labelled as DATABASE.md requires?
4. Are the score ranges in ScoreSet right? Or should they be left to the Phase 4 scoring
   spec, with only nullability fixed now?
5. Is cursor pagination over ranked sorts (`-velocity`) workable with keyset
   pagination, or should the MVP use offset?
