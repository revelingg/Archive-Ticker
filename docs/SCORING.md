# Trend scoring v1

> **Status:** Search and niche composite under review. Last reviewed: 2026-12-19 (BE-017). Owner: Codex.

## Inputs and windows

After collection commits, the worker scores active monitored entities and active
monitored keywords separately in the default workspace. Run
`python -m app.worker score` from the backend to repeat this without network calls.
The workspace row lock serializes writers. The latest successful run finish is
UTC time t. Without a success there is no cycle. The stored window is [t-14d,t).
The baseline is [t-28d,t-14d), and the level window is [t-30d,t).
Use measurement start times. Calculations use only successful runs completed by t,
with superseded observations excluded and same-series ties resolved as in
[API contracts](API_CONTRACTS.md) section 4.

Search prefers daily `trends_interest_index` in one normalization batch per comparison.
Keep source, unit, geography, language, methodology, resolution and batch separate.
Use the existing entity index (sum of present terms) or individual keyword index.
Take a median per UTC date and the median of those dates for each window.
Require 7 distinct dates per fortnight and 15 per level. Prefer a supported
comparison, then a supported level, then the newest collection and highest ID.
Exclude stale, unknown, unavailable and insufficient points. Keep measured zero.
A baseline of zero or less cannot support change. Partial dates count for coverage
but carry half strength for confidence.

When no daily batch covers both fortnights, use the newest eligible weekly
batch with four consecutive UTC starts seven days apart, two per fortnight.
Compare their medians with the same positive baseline rule. The latest numeric
partial week qualifies. Each weekly date contributes 1/28 to coverage, half
that for partial. Level remains daily. Search components record `basis`
(daily or weekly) and `step_days` (1 or 7). Component `missing_reasons` uses
`insufficient_coverage_or_nonpositive_baseline`.

An entity sum can exceed 100 because several aliases each have a 0-100
index within one request. Charts use `display_index`, the sum divided by
`components_present` when valid (API contracts section 4). Scoring uses the sum.

## Social discussion (D-019)

Only catalog entities use niche_share. Take four consecutive seven-day
windows ending on the latest Monday at 00:00 UTC by t. Keep the newest
collection per platform and week, breaking ties by highest observation ID.
Require identical platform sets and, within each platform, identical tag
sets and methodology. The niche-v1 weekly floor is 300 posts. A changed
basis gives `basis_changed` until four comparable weeks exist. Other exclusions
are `unknown_basis`, `missing_weeks`, `empty_sample`, `invalid_sample` and
`nonpositive_baseline`. Keywords use `not_applicable`.

For each platform divide summed mentions by summed sample sizes in each
fortnight. Require a positive baseline on every platform. A current zero
is valid. Average symmetric changes equally across platforms. Store ordinary
percent_change separately, also averaged equally. Platform entries include
input IDs, pooled counts, sample sizes, shares and quality. A partial week,
shortfall below 300, truncation or unverified coverage makes the family
partial (low confidence). Both current adapters have unverified coverage.
Post counts alone never establish coverage. Video remains evidence only.

## Scores and labels

All thresholds and weights in `app/services/scoring.py` are provisional
configuration for review after several real cycles. Version changes must preserve
comparability within each version. The active score_version is `v1`.

- Popularity is 100 times the fraction of eligible workspace peers at or below
  this 30-day level, including self. Compare the same subject kind, source, unit,
  geography, language and methodology family. Require at least five eligible
  subjects including self (provisional `MIN_PEERS`). With a supported level
  but fewer peers, popularity is null and peaking cannot apply. Components
  record `popularity_reason` as `insufficient_peers` alongside `peer_count`.
  Trends scales are relative to each batch. This ranks index strength within
  each subject's own range and cannot establish absolute audience size.
- For each eligible family compute 200 times (current minus baseline) divided by
  (current plus baseline). Give search and social weight 1 each,
  reducing partial social to 2/3 (60/40 with search), then
  renormalize over eligible families. The weighted symmetric percentage is
  change_14d. Velocity is 50 plus change_14d divided by 4, on a 0 to 100 scale.
- Acceleration subtracts the latest comparable velocity ending at or before
  t-14d. The 7d early warning and 30d delta use the corresponding 7d and 30d
  cutoffs. Each requires both velocities.
- Confidence is 100 times mean coverage across search and social. Eligible
  daily coverage is (measured dates + 0.5 times partial dates) divided by 28.
  Missing families contribute no coverage. Search alone can reach 50.
  Social contributes coverage 1 if validated or 0.5 if partial. Partial
  social alone scores 25 and caps overall confidence at 69. Market has
  null change, zero weight and reason `not_collected`. It is excluded from
  confidence. Missing families appear in missing_signals.
  Low is below 30, medium starts at 30 and high starts at 70.
- Without a comparison the label is insufficient_data and change, velocity,
  acceleration, confidence and band are null. Level has its own support test.
  Rising starts at 55 and fading applies at 45 or lower. Between those bounds
  a previous rise and popularity of at least 80 mean peaking, otherwise stable.

## Seasonal context

Seasonal context is null without a supported search 14-day comparison.
Require a valid sample at least 13 calendar months old and supported paired
windows in one daily or weekly batch. Choose the newest eligible batch.
Compare against 52 weeks earlier to align weekdays. Weekly points count seven
days each at their start date, with the same half-window minimum. Store symmetric
30-day level change separately from the difference in fortnightly velocity.
A repeated direction within five velocity points is seasonal, otherwise unusual.
Unsupported context is null. Seasonal support is independent of the momentum resolution.

## Storage, evidence and reports

Store input IDs, counts, quality, baselines, actual weights, context, previous
velocity and driver references with each score. Append a recalculation when the
stored result or provenance changes. Numeric column comparisons use ten decimal
places. Identical retries write nothing.

Keep up to ten distinct references from the last fortnight. Rank recent posts
by plays (fallback to likes only when absent) divided by age in days, floored
at one day. Rank verified rising query links by collection recency, taking one
per candidate. Break ties by ascending ID and alternate starting with posts.
Resolve active records on read, withholding expired or redacted excerpts.
No author data or excerpt copies go into scores.

The latest scored entity cycle feeds the moving-now report. Medium and high
confidence rises go to buy_or_source. Other rises and stable rows with positive
7d change go to watch. On the first scored cycle, change_7d is null, so stable
rows need a later cycle with a comparable prior velocity to enter watch.
Peaking and fading share the last bucket. Sort by velocity
descending (ascending in the last bucket), confidence descending, then entity ID.
Include the first three available drivers. Dashboard lead uses highest supported
velocity and most accelerated uses up to ten supported accelerations descending.
