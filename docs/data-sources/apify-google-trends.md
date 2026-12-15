# Google Trends via Apify (`apify/google-trends-scraper`)

> **Status:** approved: local research only (D-011) · Last reviewed: 2026-12-15 (DOC-009).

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
- **Inputs used** include `isMultiple=true` and one entry in `searchTerms`, such as
  `["Dior Jeans, Dior Denim, Dior Denim Jeans"]`. A comma inside a term skips the run
  with `comma_in_term`. Use `geo=US`. Refresh currently uses `timeRange=today 3-m`; D-014
  approves `today 1-m`, which is **pending BE-008**. The
  initial pull uses only `customTimeRange` for the window (D-013), with two UTC dates
  (`YYYY-MM-DD YYYY-MM-DD`) from 15 calendar months ago through today. The start day
  is capped at month end. Weekly samples span seven days. Set `maxItems=1` in both
  Actor input and run parameters.
- **Cost** is pay-per-event. On 2026-12-15 the first successful poll showed only
  the $0.00005 start charge. Final `usageTotalUsd` included the $0.006 result
  for a total of $0.00605. After fetching the dataset, the client reads the run
  again and takes the highest observed run total, summed event charges or
  item count times result price plus one-time charges. A failed read or incomplete
  result count keeps the full reservation. On polling timeout the client also
  attempts to abort the run.
- **Retention, attribution:** the data is kept locally; the UI attributes "Google Trends".
- **May it be sent to an AI provider?** **Unknown, pending verification** of Google's
  terms.
- **Personal data:** none.
- **Gaps:** scraper breakage when Google changes; a 0 means insufficient data; scales
  differ across runs.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011. Approved for local research; commercial use is
  not approved.
