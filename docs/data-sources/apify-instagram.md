# Instagram via Apify

> **Status:** approved: local research only (D-011) · Last reviewed: 2026-12-15 (DOC-005).

- **Actors:**
  - `apify/instagram-scraper`: hashtag *details*, including `postsCount`.
  - `apify/instagram-hashtag-scraper`: recent posts or reels for a hashtag or keyword.
  - `apify/instagram-reel-scraper`: reels from known profiles or URLs (later).
- **Access:** the Apify API with `APIFY_API_TOKEN`. **Instagram's terms restrict automated
  collection.** The owner accepted this risk for local research use only (D-011).
- **Fields used:**
  - Hashtag details: `postsCount`, the total posts on a hashtag. Snapshotted daily, its
    growth is a strong interest signal.
  - Posts and reels: `id`, `shortCode`, `timestamp`, `likesCount` (−1 means
    hidden, stored as unknown), `commentsCount`, `videoPlayCount`, `hashtags[]`, and
    `caption` (excerpt only).
- **Hidden likes:** follow [aggregate quality](apify-google-trends.md). All hidden
  gives NULL/unknown. Mixed samples give a partial visible subtotal with coverage.
- **Metrics:**
  - `instagram_hashtag_posts_total` (social_discussion, raw snapshot);
  - `instagram_posts_count` (social_discussion, sampled posts per day);
  - `instagram_likes_sum` and `instagram_comments_sum` (social_discussion, sampled);
  - `instagram_reel_plays_sum` (video_attention, sampled).
- **Not stored:** `ownerUsername`, `ownerFullName`, `ownerId`, `taggedUsers`, comment
  text, or images.
- **Limits:**
  - Public content only; counts are point-in-time snapshots.
  - One content type per run.
  - The hashtag scraper has no date filter, so recency comes from `timestamp`.
- **Cost:** about $1.50–2.70 per 1,000 results, by plan (Actor READMEs). The free $5
  covers about 2,000 results a month.
- **May it be sent to an AI provider?** **Unknown, pending verification.** Only caption
  excerpts would be sent, with no user identities.
- **Retention:** M3b adds `source_records.excerpt_redacted_at` and `source_status`
  (`active` or `deleted`). Set `title` and `text_excerpt` to NULL 90 days after
  the original `collected_at`, including evidence. Record the redaction time.
  On confirmed provider deletion, redact immediately and mark the record deleted.
  Evidence retains the record reference, safe link if available, dates and counts.
  Remove dependent excerpt copies at the same time.
- **Metadata:** allow only postsCount, likesCount, commentsCount, videoPlayCount
  in `raw_metadata_json`. Strip handles from excerpts before storage.
- **Links:** discard raw URLs. Build `https://www.instagram.com/p/<shortCode>/` from the post code.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011.
