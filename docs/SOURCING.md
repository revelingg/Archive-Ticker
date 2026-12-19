# Sourcing engine and shared inventory

> **Status:** Design only, **parked** (owner decision 2026-12-19: marketplace work waits until the trend board works; no paid collection authorised) · Last reviewed: 2026-12-19 (D-018).
> Read with [ARCHITECTURE.md](ARCHITECTURE.md) §11 (two engines), [KNOWLEDGE_BASE.md](KNOWLEDGE_BASE.md) and [DATA_POLICY.md](DATA_POLICY.md).

The sourcing engine finds marketplace listings, checks they are still available, and matches them to canonical
designers and items from the shared knowledge layer. It powers **Witch Hunt** (find a requested garment, with
optional size and price) and, with the trend engine, **Auto Sourcer** (match emerging demand to inventory).

## 1. Evidence rules (non-negotiable)

- **Supply is not demand.** Listing counts, asking prices and sold-out labels never establish rising demand or a
  completed sale. Demand comes only from the trend engine.
- **Unknown is not available.** Inventory whose status is expired, unverified or unrefreshed is hidden. It's never
  shown as available, and a failed collection never means "zero supply".
- **Asking is not paid.** An asking price is shown as an asking price, never as a sale or landed cost.

## 2. Shared collection, private preferences

Collection is **shared**, while preferences are **private**:

- **Collection key:** `source` + `region` + canonical brand or product + normalised query constraints. Users who
  follow the same brand reuse the same collection.
- **One job per key at a time:** concurrent requests for a key are coalesced into a single in-flight job, and the
  other requests wait for its result. A page load **never** launches a paid job. Collection runs only on budgeted
  schedules or on explicit, capped actions.
- **One row per listing:** each listing is stored once per `source` + listing ID, and associated with canonical
  brands and products so any user can filter the same inventory. A logical brand collection needs no table of its own.
- **Private filters:** user filters, saved searches, sizes, price limits and alerts live in per-user rows. They never
  shape the shared collection, and other users never see them.
- **Reused enrichment:** translation and garment identification are cached by the listing's **content revision**. A
  price-only change updates the price without another model call.
- **Central budget:** spend is tracked account-wide, including manual runs. Uncertain runs are reconciled before any
  retry (the same pattern as the BE-013 planner ledger).

### Worked example: two users follow Undercover

| Time | What happens |
|---|---|
| 10:00:00 | **A** (size 3, up to $800) and **B** (any size, Japan only) open Undercover at the same moment. Both map to the shared key `undercover · all regions`. There's no fresh data (a cache miss). |
| 10:00:00 | **One** scheduled-refresh job is enqueued for the key, and B's request joins it. Neither page load launches a paid run, so both see "refreshing" with the last valid results, if any. |
| 10:02 | The job stores 40 listings, one row per source and listing ID. Identification and translation run once per content revision. |
| 10:02 | A sees the shared listings filtered by **A's private** size and price limits; B sees the same listings filtered to Japan. Neither sees the other's filters or alerts. |
| next day | A seller cuts one price. Only the price updates, with no new identification call. |
| refresh fails | The source errors on the next refresh. Rows still inside their allowed lifetime stay visible with their age; rows past it are **hidden**, not shown as available. The failure is logged and doesn't count as "no supply". |
| auction ends | A listing whose auction deadline has passed disappears at the deadline, whatever the refresh state. |

## 3. Lifecycle

| Stage | Rule |
|---|---|
| Collected | Read only from completed, budgeted runs. Normalised to the shared schema with source, region, currency and listing ID |
| Fresh | Shown with its age. Re-checked in the background before it ages out |
| Aging | Background refresh within its allowed lifetime |
| Expired, sold or unverified | Hidden. Never shown as available |
| Removed | Temporary rows are dropped after 48 hours (D-018). No permanent listing archive has been approved |

## 4. Decided parameters (D-018) and what stays open

- **Marketplaces:** every marketplace reachable through Apify, so search covers them all in one place. Each source
  still passes its own review of terms, rights and data quality before activation. Sources whose terms forbid
  automated access stay off.
- **Budget:** the Apify Starter plan ($19 a month) for single-user testing. Production budgets are open.
- **Retention:** listings are collected in scheduled batches and **kept up to 48 hours**. User refreshes read from
  the cache in segments and never launch a paid run. Each listing shows when it was last checked. Expired, sold or
  unverified listings are hidden.
- **Still open:** when to unpark (after the trend board works), and the refresh cadence within the 48-hour window.
