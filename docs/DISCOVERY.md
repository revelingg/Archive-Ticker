# Discovery engine: from seeds to trends

> **Status:** M6a planner implemented, expansion proposed · Last reviewed: 2026-12-17 (BE-012).

This document explains how Archive Ticker finds what is trending, starting only from its
seeds. The owner's direction is in D-012, D-013 and D-014: discovery starts from the
seeds, uses sub-30-day windows, and runs a biweekly cycle. Nothing below is implemented
yet. M4 and M6 build it.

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
| **Focus** | Seeds whose radar momentum, rising queries or **creator spike** crossed a threshold, plus owner-pinned seeds | TikTok newest-first, Instagram hashtag posts, and Instagram keyword reels for the expanded queries | about $0.50–1.00 per seed |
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
