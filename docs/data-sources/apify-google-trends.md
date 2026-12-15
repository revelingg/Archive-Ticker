# Google Trends via Apify (`apify/google-trends-scraper`)

> **Status:** approved: local research only (D-011) · Last reviewed: 2026-12-15 (BE-003).

- **Official docs and access method:** https://apify.com/apify/google-trends-scraper. It is
  run through the Apify API with `APIFY_API_TOKEN`. Google has no public Trends API for
  this, and the Actor's own FAQ says legality depends on Google's terms.
- **Eligibility / owner action:** an Apify account and token (O6), plus a spend limit.
- **Fields:**
  - `interestOverTime_timelineData[]`: `time` (unix seconds), `value[]` (0–100 per term),
    `hasData[]`, `isPartial`.
  - `relatedQueries_top` and `relatedQueries_rising` (query, value).
  - `interestBySubregion`.
- **Signal and quality mapping:**
  - `signal_family = search_interest`, `value_nature = normalized`, unit `index`.
  - `hasData=false or value=0` → `quality_status = insufficient`, value null.
  - For numeric values only, `isPartial=true` → `partial`.
  - Related queries → **alias and keyword discovery candidates** (D-010).
- **Alias sum:** combine only terms on the same scale in one comparison group.
  Apply these rules in order to each period, including sampled social sums.
  Missing components never contribute zero.

  | Numeric components | Value | Quality |
  |---|---|---|
  | None, even in a partial period | NULL | `insufficient` for Trends or `unknown` for hidden counts |
  | Some | Numeric subtotal | `partial` with `components_present` and `components_total` in `metadata_json` |
  | All | Sum | `measured` unless the provider flags the period as `partial` |

- **Storage:** each comparison group has its own `trends-v1:<run-id>` methodology.
  Within each UTC day, average available intraday readings per term before summing.
  Keep weekly and calendar-month windows. Mark an unfinished month partial when
  numeric. Candidate queries that match after removing punctuation and spaces
  are flagged as possible aliases. Other new queries enter keyword review.
  Neither type is activated automatically.
- **Comparability:** the same rules as the [CSV note](google-trends-csv.md). Each run's
  term set is one comparison group, and an entity's aliases are requested **together**
  (up to 5) so they share a scale.
- **Inputs used:** `searchTerms`, `timeRange` (e.g. `today 5-y` for backfill, `today 3-m`
  for refresh), `geo` (US), `maxItems`.
- **Cost:** "from $3.00 / 1,000 results" on the Actor page; the pricing page says
  "$1 / 1,000 + usage". **The two conflict**, so the real cost is measured on the first
  run. One result is one search-term set.
- **Retention, attribution:** the data is kept locally; the UI attributes "Google Trends".
- **May it be sent to an AI provider?** **Unknown, pending verification** of Google's
  terms.
- **Personal data:** none.
- **Gaps:** scraper breakage when Google changes; a 0 means insufficient data; scales
  differ across runs.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011. Approved for local research; commercial use is
  not approved.
