# TikTok via Apify

> **Status:** approved: local research only (D-011); commercial use denied · Last reviewed: 2026-12-15 (BE-008).

- **Actors:** `clockworks/tiktok-scraper` (search queries, hashtags, date filters) and
  `clockworks/tiktok-hashtag-scraper` (hashtag posts).
- **Access:** the Apify API with `APIFY_API_TOKEN`. **TikTok's US terms prohibit
  automated extraction without written approval** (specification §4C). The owner
  accepted this risk for local research use only (D-011). This must never be used
  commercially without a licensed source.
- **Fields used:** `id`, `createTimeISO`, `playCount`, `diggCount` (likes),
  `shareCount`, `commentCount`, `collectCount` (saves), `hashtags[].name`, `text`
  (excerpt), `isAd` and `isSponsored` (to exclude ads).
- **Metrics:**
  - `tiktok_videos_count` (video_attention, sampled per collection per query);
  - `tiktok_plays_sum` (video_attention);
  - `tiktok_likes_sum`, `tiktok_shares_sum`, `tiktok_saves_sum`, and
    `tiktok_comments_sum` (social_discussion).

  All are sampled: the Actor returns about 400–800 results per hashtag. Per-video
  snapshots over time give the change in plays.
- **Not stored:** `authorMeta` (name, id, followers), `mentions`, or music metadata.
- **Cost:** pay-per-event. Free-tier prices: `tiktok-scraper` charges $0.0037 per
  result plus $0.001 per start; `tiktok-hashtag-scraper` charges $0.003 per video.
  Date, popularity and sorting filters are charged add-ons, so leave them off.
- **Run charge cap:** `clockworks/tiktok-scraper` rejects runs whose
  `maxTotalChargeUsd` is **below $0.50** (HTTP 400,
  `max-total-charge-usd-below-minimum`). The M3b adapter must send a per-run cap of
  at least $0.50, using max(computed ceiling, 0.50).
- **Reservation impact:** the budget guard reserves that cap until settlement, and
  admits a run only while month-to-date spend plus reservations plus the new cap is at
  most the budget. Count both spend and outstanding reservations as committed. With a $1.00 budget and
  $0.50 caps:
  - nothing committed: two runs fit;
  - more than $0 and at most $0.50 committed: one run fits;
  - more than $0.50 committed: none fit.
- **Live verification (2026-12-15, owner-approved):**
  - Input: `searchQueries=["dior jeans"]`, `searchSection=/video`, `resultsPerPage=5`.
  - Result: 5 videos for a final $0.0195.
  - Every metric field above was present, along with `textLanguage`.
  - `authorMeta`, `mentions`, `detailedMentions`, `webVideoUrl` and `mediaUrls` were
    also returned, and must be dropped.
- **May it be sent to an AI provider?** **Unknown, pending verification**, and only for
  caption excerpts.
- **Retention:** M3b uses `source_records.excerpt_redacted_at` and `source_status`
  (`active` or `deleted`). Set `title` and `text_excerpt` to NULL 90 days after
  the original `collected_at`, including evidence. Record the redaction time.
  On confirmed provider deletion, redact immediately and mark the record deleted.
  Evidence retains the record reference, safe link if available, dates and counts.
  Remove dependent excerpt copies at the same time.
- **Metadata:** allow only playCount, diggCount, shareCount, commentCount, collectCount
  in `raw_metadata_json`. Strip handles and URLs before storing up to 280 characters per excerpt.
- **Links:** discard raw URLs. Discard `webVideoUrl` because it contains a handle. Keep the video ID and omit the link until a handle-free URL is verified.
- **M3b snapshots:** Every 14 days by default, optionally weekly or daily. Use one video query. Exclude ads and sponsored items before aggregation.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011.
