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
  - Posts and reels: `id`, `shortCode`, `url`, `timestamp`, `likesCount` (−1 means
    hidden, stored as unknown), `commentsCount`, `videoPlayCount`, `hashtags[]`, and
    `caption` (excerpt only).
- **Metrics:**
  - `instagram_hashtag_posts_total` (social_discussion, raw snapshot);
  - `instagram_posts_count` (sampled posts per day);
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
- **Personal data:** captions can contain personal data. Only short excerpts are stored,
  and they are retained 90 days unless they become evidence.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011.
