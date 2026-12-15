# Google Trends via Apify (`apify/google-trends-scraper`)

> **Status:** approved: local research only (D-011) · Last reviewed: 2026-12-15 (DOC-005).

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
  - `hasData=false` → `quality_status = insufficient`, value null.
  - `isPartial=true` → `partial`.
  - Related queries → **alias and keyword discovery candidates** (D-010).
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
