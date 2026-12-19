# Discovery engine: from seeds to trends

> **Status:** M6a planner implemented (offline; live plan pending O5 credits); M6b radar implemented offline, higher tiers and niche trigger pending · Last reviewed: 2026-12-19 (BE-016).

This document explains how Archive Ticker finds what is trending, starting only from its
seeds. The owner's direction is in D-012, D-013 and D-014: discovery starts from the
seeds, uses sub-30-day windows, and runs a biweekly cycle.

**Implemented and pending:**

- **Implemented:**
  - **M4 scoring** (14-day against 14-day momentum, with the weekly fallback from BE-011).
  - **The M6a planner (BE-012, offline):** it reads catalog names, aliases and keywords and KB claims, proposes
    searches with claim provenance and dated tenures, and enforces the OpenAI budget.
  - M6b scheduled radar and query retirement.
- **Not yet built:**
  - focus and deep-dive collection;
  - candidate extraction and the review queue (§5);
  - a live OpenAI plan (pending O5 credits).
- **Experimental:** the niche trigger (§8).

## 1. Principle

No item is chosen in advance. The engine starts from the seeded designers and works
outwards. It must *discover* that, for example, Dior jeans are moving, then show why,
the way a stock page pairs a price move with the news behind it.

## 2. The seed graph

Each seeded designer expands into a graph. Every node is a source of queries:

| Node | Example (Dior) | Where it comes from |
|---|---|---|
| Brand and aliases | Dior, Christian Dior, Dior Homme | The seed catalog |
| Creative directors, with **dated tenures** | Hedi Slimane at Dior Homme; Kris Van Assche at Dior Homme | Verified from a cited source before seeding (D-012) |
| Eras and collections | Dior Homme AW2008 "Lumière du Nord" | Learned from collected evidence |
| Item categories | jeans, leather jacket, boots, shirt | A fixed, generic **extraction vocabulary**. It is used to recognise mentions, not as queries |
| Named items | Luster jeans, glitter jeans, Bloodluster jacket, L01 | Learned: rising queries, captions and repeated n-grams |
| Language variants | エディスリマン, 에디 슬리먼 | Generated for markets where the evidence shows activity |

Tenure dates decide attribution. The 2026-12-15 pilot surfaced a "Dior Homme archive"
reel of an AW12 puffer, which was Kris Van Assche's era, not Hedi Slimane's. Without
tenure dates, that attention would be credited to the wrong designer.

## 3. Query generation

The model (OpenAI, D-017; planner built in M6a) is responsible for widening the
search. It proposes queries, each traced to the catalog or knowledge-base facts it came
from; it never produces measurements.

- **Seeds only at the start (D-014).** The first cycle queries only the brand, its
  aliases and its creative directors.
- **Name × item category queries begin only after the evidence surfaces that category**
  for that seed. An example is jeans appearing in Hedi Slimane's rising queries.
- **A candidate becomes tracked only after review** in the queue.
- **Query families per node, once unlocked:**
  - the name alone;
  - name × item category;
  - name × era;
  - named item;
  - creator × brand;
  - the same queries in other languages.
- **Expansion is evidence-led.** New queries come from:
  - the last cycle's rising queries;
  - frequent caption n-grams;
  - hashtags;
  - tenure links.
- **Every query is stored with its provenance:** why it was generated, and from which
  evidence. Queries that keep returning nothing are retired.
- **Privacy (D-011, DATA_POLICY).**
  - Post authors are never stored.
  - Only sanitized excerpts are kept, with handles and URLs stripped, and they are
    redacted after 90 days.
  - Sending source text to an AI provider stays subject to that provider's clearance.
    That clearance is still pending in each source note.
- **Brands with large beauty and fragrance lines** (for example Dior's lip balm,
  advent calendar and Sauvage) have that traffic separated into its own category.
  Otherwise seasonal beauty demand drowns the fashion signal.

## 4. Two kinds of signal

The pilots on 2026-12-15 showed that sources differ in what they can prove:

| Role | Source and mode | Why |
|---|---|---|
| **Momentum** (is it moving now?) | TikTok search sorted newest-first, giving the posting rate (videos per day) | **A sample estimate.** The time span of the newest N returned videos estimates the rate. Growth is claimed only when both windows have comparable coverage, meaning the result cap did not cut off the older window |
| Momentum | Google Trends `today 1-m`, comparing 14 days with 14 days | A daily, consistent index |
| Momentum | Instagram hashtag posts (recent feed) | Recent posts ordered by time |
| **Discovery** (what is it?) | Instagram keyword search for reels: `apify/instagram-hashtag-scraper` with `keywordSearch=true` and `resultsType=reels` (an approved Actor, not the reel scraper excluded by D-012) | Relevance-ranked and often old (33 of the 62 dated reels were over 90 days old; 1 of 63 had no timestamp), but rich in named pieces and seasons |
| Discovery | TikTok most-relevant search | High-engagement examples and the vocabulary around them |
| Discovery | Trends related and rising queries | Names the specific items people search for |
| *Not usable* | Instagram hashtag totals (`apify/instagram-scraper` details) | Returned 0 for every hashtag tested. **Follow-up:** the Instagram source note still calls hashtag `postsCount` growth a strong signal. It needs revising when M6 is briefed |

## 5. Extraction and candidates

1. **Extract** from each collected post, video and rising query:
   - item categories, using the generic vocabulary with word-boundary matching;
   - named items, from repeated n-grams and rising queries;
   - creator mentions;
   - era markers, such as seasons and years.
2. **Attribute** each mention to brand × item, and to a creator when the tenure dates
   match.
3. **Score** each candidate on the D-014 windows:
   - 14 days against the previous 14;
   - posting rate;
   - engagement velocity (plays per day since posting).
4. **Promote** rising candidates into the review queue (`keyword_discoveries`), with
   their evidence. Once approved, a candidate becomes a tracked keyword or entity and
   gets its own queries in the next cycle.
5. **Report.** Each cycle ends with a ranked "what's moving now" list, in three groups:
   - buy or source;
   - watch;
   - peaking or fading.

   Each line carries its drivers.

## 6. Scaling to every seed: tiers

Running full social collection for 105 designers every cycle would cost roughly $80
per cycle at 2026-12-15 free-tier prices (about $0.80 per designer). The engine
therefore runs in tiers:

| Tier | Who | What runs each biweekly cycle | Approximate cost |
|---|---|---|---|
| **Radar** | Every seeded designer and creative director | Google Trends only, with up to 5 terms per run, plus related and rising queries | about $0.006 a run, or about $1–2 a cycle for everything |
| **Focus** | Evidence-backed seeds or owner pins | Planned analysis of matches in the shared niche sample (D-019) | No per-seed social launches |
| **Deep dive** | Candidates promoted in the last cycle | The focus set, plus named-item queries and language variants | Budgeted per candidate |

Thresholds, the size of the focus set and the monthly budget are owner decisions. They
are financial and get escalated when M6 is built.

## 7. Evidence from the 2026-12-15 pilots

The question was: starting only from the seeds Dior, Dior Homme and Hedi Slimane, does
the engine find what is moving?

- **From the brand seed "Dior":** no fashion signal. The rising queries were beauty and
  holiday: lip balm, advent calendar, gift sets.
- **From the creator seed "Hedi Slimane":**
  - Search interest rose 97–170% (14 days against the previous 14).
  - The post-count comparisons below are sample estimates.
  - His top related query is "hedi slimane jeans".
  - The rising queries include "hedi slimane clothes" and "hedi slimane leather jacket".
  - In posts, jeans and denim are the most-mentioned garment, and "luster" appears.
- **Cross-check against a targeted scrape:**
  - Dior Jeans posting on TikTok rose about 5× (41 videos against 8, 14 days against
    14). This is a **sample estimate**: the newest 60 videos reached back to October 19,
    so both windows were covered.
  - "Dior Denim" searches rose 103%.
  - "dior glitter jeans" was the top rising query.
- **Conclusion:** creator seeds and query expansion are what make discovery work. The
  brand seed alone missed the trend.

## 8. Weekly niche sampling (implemented offline, D-019)

The worker divides 500 recent candidates per platform across NICHE_TAGS,
defaulting to archivefashion, archivedesigner and designervintage. It never
widens the search. It filters to the previous Monday-to-Monday UTC week,
orders newest first and deduplicates platform IDs and explicit originalPostId
links. Copies without those links can remain. Neither adapter establishes
popularity under approved inputs, so the separate 100-post leads target
reports a full shortfall. No lead enters the denominator.

Caption and hashtag matches use case and accent folding, word boundaries,
Japanese script, catalog names and aliases, KB names and current single-source
or corroborated known_as claims including codes. A single four-digit year
and one compatible creative director tenure can add a creator attribution.
Ambiguous transition years get no inferred creator. Direct mentions stand
independently. The lexical matcher can be replaced for future retrieval.

Each entity's niche_share divides distinct matched posts by all distinct
eligible posts on its platform. Below 300 is partial, as is any unproven
coverage, including both current adapters. Local sorting cannot establish
coverage. Empty samples yield NULL. Scoring remains pending.

### Experimental investigation trigger

The owner's local prototype explores discovery inside the **archive-fashion niche**, starting from
`#archivefashion`. It is recorded here as **experimental lead generation**. It doesn't change any score, label,
window or seed eligibility in [SCORING.md](SCORING.md).

- **Two kinds of sample, kept apart:**
  - a *comparable* recent sample, used to measure change: the exploratory target is about 500 unique eligible
    posts per platform per weekly window, with a provisional floor of 300;
  - a *popular* sample of about 100 videos, used only to find leads.
- **One viral video is a lead, not a trend.**
- **The investigation trigger:** within a rolling 7 days, five **distinct** qualifying videos discussing one
  canonical topic on one platform flag that topic for investigation, with the evidence IDs attached.
- **Guards before any rollout:**
  - resolve aliases to the canonical topic upstream;
  - treat reposts with new IDs as the same evidence;
  - suppress repeat triggers for the same evidence;
  - calibrate "viral" against the niche, not against raw view counts;
  - never broaden queries to general fashion to fill a quota; report shortfalls instead.
- **What a trigger produces:** a candidate for baseline comparison. It creates no paid work, makes no trend
  declaration and adds nothing to the board automatically. Whether flagged topics enter the review queue
  automatically is **hypothetical** until the owner decides.

### Open conflicts with accepted scoring (for owner review; nothing changed)

| Proposal | Accepted rule today | Decision needed |
|---|---|---|
| A niche *matched-share* measure for social momentum (topic share of the niche sample, window against window) | Social and video components stay **null** until comparable, untruncated, time-ordered samples are documented (SCORING.md) | Whether the niche sample, once its coverage is validated, can satisfy that requirement |
| A floor of 300 posts per window | No social floor is defined, because social isn't scored | Calibrate the floor's stability and uncertainty before using it for any label |
| Weekly niche windows | 14-day against 14-day momentum (D-014) | Keep 14 against 14 for scores; weekly windows only for leads, unless the owner changes D-014 |
| Radar searches running automatically within the caps | M6b schedules eligible approvals | Automatic within budget (D-018) |

## M6a planner

From backend run python -m app.worker plan --seed saint-laurent --dry-run
to print a billable preview without saving proposals. Omit --dry-run to save.
Only active designer seeds qualify. The radar-v2 prompt asks OpenAI to select
exact candidates built from catalog:name, catalog:alias and catalog:keyword
references suffixed with a UUID, and current KB claim UUIDs. Rejected and
superseded claims are excluded. Invalid batches fail together.

Only brand and alias name queries and creator_brand queries are first-cycle
eligible. The latter require an incoming single-source or corroborated director
claim with a start date. Search for the person followed by the brand, omitting
the brand if already present. Keep dates and precision separately per claim.
Merge equivalent searches ignoring case and whitespace, retaining all references.
Prefer first-cycle eligibility and creator attribution on ties. Only named KB
collections supply name_era choices.
Keywords, name_era, named_item and language_variant choices carry
requires_evidence=true. All use tier radar. Review does not spend Apify credits.

## M6b scheduled radar

New radar proposals without evidence requirements receive automatic approval
under radar-v1. Historical decisions stand. Each cycle checks monitored seeds
in the workspace. Equivalent approved queries share one input and retain all
plan IDs. Rejected, retired and evidence-gated terms are excluded, including
from fallback. Without eligible approvals, Trends uses the canonical name and
aliases. The worker reports a skip when nothing remains.

Scheduled cycles launch only Google Trends, in groups of up to five terms.
Seed settings never trigger social or video runs. D-019 reserves social
discovery for a separate niche sample. Each Actor launch requires budget
admission. A budget refusal stops launches and preserves completed writes.
The scheduler never generates plans or calls OpenAI.

RADAR_EMPTY_CYCLES is a positive integer (default 3). A complete cycle with
no non-null Trends measurement for a term increments its query streak once.
Group totals cannot rescue an empty term. A measurement resets the streak.
Failures, skips, pending billing and replayed Trends deliveries leave the
affected streak unchanged. A budget interruption skips all streak updates.
At the threshold the worker retires the query with reason empty_cycles.
