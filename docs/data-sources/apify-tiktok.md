# TikTok via Apify

> **Status:** approved: local research only (D-011); commercial use denied · Last reviewed: 2026-12-15 (DOC-005).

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
  - `tiktok_videos_count` (video_attention, sampled per day per query);
  - `tiktok_plays_sum` (video_attention);
  - `tiktok_likes_sum`, `tiktok_shares_sum`, `tiktok_saves_sum`, and
    `tiktok_comments_sum` (social_discussion).

  All are sampled: the Actor returns about 400–800 results per hashtag. Per-video
  snapshots over time give the change in plays.
- **Not stored:** `authorMeta` (name, id, followers), `mentions`, or music metadata.
- **Cost:** "from $1.00–1.70 / 1,000 results". The date filters are charged extras.
- **May it be sent to an AI provider?** **Unknown, pending verification**, and only for
  caption excerpts.
- **Retention:** M3b adds `source_records.excerpt_redacted_at` and `source_status`
  (`active` or `deleted`). Set `title` and `text_excerpt` to NULL 90 days after
  the original `collected_at`, including evidence. Record the redaction time.
  On confirmed provider deletion, redact immediately and mark the record deleted.
  Evidence retains the record reference, safe link if available, dates and counts.
  Remove dependent excerpt copies at the same time.
- **Metadata:** allow only playCount, diggCount, shareCount, commentCount, collectCount
  in `raw_metadata_json`. Strip handles from excerpts before storage.
- **Links:** discard raw URLs. Discard `webVideoUrl` because it contains a handle. Keep the video ID and omit the link until a handle-free URL is verified.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011.
