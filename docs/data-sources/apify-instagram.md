# Instagram via Apify

> **Status:** approved: local research only (D-011) · Last reviewed: 2026-12-15 (BE-005).

- **Actors:**
  - `apify/instagram-scraper`: hashtag *details*, including `postsCount`.
  - `apify/instagram-hashtag-scraper`: recent posts or reels for a hashtag or keyword.
    The hashtag input accepts no spaces or punctuation (`diorjeans`).
  - `apify/instagram-reel-scraper`: reels from **profiles or reel URLs only**, with no
    search. It suits brand accounts, such as `dior`.
  - **Unapproved candidate** for hashtag totals:
    `apify/instagram-hashtag-analytics-scraper`. It is not in the DATA_POLICY register,
    so it is not used until it is approved there. About $0.0023 per hashtag plus
    $0.001 per start; not run.
- **Access:** the Apify API with `APIFY_API_TOKEN`. **Instagram's terms restrict automated
  collection.** The owner accepted this risk for local research use only (D-011).
- **Fields used:**
  - Hashtag details: `postsCount`, the total posts on a hashtag. Snapshotted per collection, its
    growth is a strong interest signal.
  - Posts and reels: `id`, `shortCode`, `timestamp`, `likesCount` (−1 means
    hidden, stored as unknown), `commentsCount`, `videoPlayCount`, `hashtags[]`, and
    `caption` (excerpt only).
- **Hidden likes:** follow [aggregate quality](apify-google-trends.md). All hidden
  gives NULL/unknown. Mixed samples give a partial visible subtotal with coverage.
- **Metrics:**
  - `instagram_hashtag_posts_total` (social_discussion, raw snapshot);
  - `instagram_posts_count` (social_discussion, sampled posts per collection);
  - `instagram_likes_sum` and `instagram_comments_sum` (social_discussion, sampled);
  - `instagram_reel_plays_sum` (video_attention, sampled).
- **Not stored:** `ownerUsername`, `ownerFullName`, `ownerId`, `taggedUsers`, comment
  text, or images.
- **Limits:**
  - Public content only; counts are point-in-time snapshots.
  - One content type per run.
  - The hashtag scraper has no date filter, so recency comes from `timestamp`.
- **Cost:** pay-per-event. Free-tier prices: $0.0026 per hashtag-scraper result,
  $0.0026 per reel plus $0.001 per reel-scraper start, and $0.0027 per
  instagram-scraper result. The final charge appears in `usageTotalUsd` a few
  seconds after the run succeeds (BE-004).
- **Live verification (2026-12-15, owner-approved):**

  | Actor and input | Result | Final cost |
  |---|---|---|
  | Hashtag scraper, `#diorjeans`, posts, limit 5 | 5 posts | $0.013 |
  | Reel scraper, profile `dior`, limit 3 | 3 reels | $0.0088 |
  | `instagram-scraper` details, `#diorjeans` tag page | 1 item, but `postsCount` **was 0** | $0.0027 |

  - The post and reel results had the metric fields above. They also had
    `ownerUsername`, `ownerFullName`, `ownerId`, `mentions`, `latestComments`,
    `firstComment` and `taggedUsers`, which the allowlist must drop.
  - `postsCount=0` on an active hashtag is not trustworthy. Before M3b relies on
    `instagram_hashtag_posts_total`, it needs a second check: a retry, or the candidate
    above once approved. Until then, treat a 0 as `unknown`, not as a measured zero.
- **May it be sent to an AI provider?** **Unknown, pending verification.** Only caption
  excerpts would be sent, with no user identities.
- **Retention:** M3b uses `source_records.excerpt_redacted_at` and `source_status`
  (`active` or `deleted`). Set `title` and `text_excerpt` to NULL 90 days after
  the original `collected_at`, including evidence. Record the redaction time.
  On confirmed provider deletion, redact immediately and mark the record deleted.
  Evidence retains the record reference, safe link if available, dates and counts.
  Remove dependent excerpt copies at the same time.
- **Metadata:** allow only postsCount, likesCount, commentsCount, videoPlayCount
  in `raw_metadata_json`. Strip handles and URLs before storing up to 280 characters per excerpt.
- **Links:** discard raw URLs. Build `https://www.instagram.com/p/<shortCode>/` from the post code.
- **M3b snapshots:** Weekly by default, optionally daily. Posts, brand reels and hashtag details have separate budgets. Zero or missing totals are unknown.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011.
