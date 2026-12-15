# Reddit via Apify (`trudax/reddit-scraper-lite`)

> **Status:** not used (D-012) · Last reviewed: 2026-12-15 (DOC-007).

The live check on 2026-12-15 found a 10-result minimum and a cost of $0.0627 (final, at the $0.05 cap) for 4 posts
in 5 minutes without a session token. Reddit stays out until a cheaper access path is
found. The details below are kept for that review.

- **Actor:** `trudax/reddit-scraper-lite`. It is a community Actor, not Apify's own,
  described as an "unofficial Reddit API".
- **Access:** the Apify API with `APIFY_API_TOKEN`. **No Reddit session token is used**,
  because tokens carry account risk.
- **Fields used:** `id`, `communityName`, `title` and `body` (excerpts),
  `createdAt`, `upVotes`, `numberOfComments` (these need `includeMediaLinks=true`),
  `dataType`.
- **Metrics:**
  - `reddit_posts_count` (social_discussion, per collection per query);
  - `reddit_comments_sum`;
  - `reddit_upvotes_sum`.

  All are sampled.
- **Limits:** without a token, search covers posts only, with relevance ordering reported, over about
  the **last 7 days**, and may lag. Reddit lists stop at about 1,000 items. So collection
  must run **at least weekly** to avoid gaps.
- **Not stored:** `username`, `userId`, or comment bodies.
- **Cost:** "from $1.00 / 1,000 results" plus platform usage (the README says under $4
  per 1,000 in usage).
- **May it be sent to an AI provider?** **Unknown, pending verification.** Only title
  and body excerpts would be sent.
- **Retention:** M3b uses `source_records.excerpt_redacted_at` and `source_status`
  (`active` or `deleted`). Set `title` and `text_excerpt` to NULL 90 days after
  the original `collected_at`, including evidence. Record the redaction time.
  On confirmed provider deletion, redact immediately and mark the record deleted.
  Evidence retains the record reference, safe link if available, dates and counts.
  Remove dependent excerpt copies at the same time.
- **Metadata:** allow only upVotes, numberOfComments, dataType
  in `raw_metadata_json`. Strip handles and URLs before storing up to 280 characters per excerpt.
- **Links:** discard raw URLs. Build `https://www.reddit.com/comments/<id>/` from the post ID.
- **M3b snapshots:** Weekly by default, optionally daily. Request sort=new without session tokens. Actual ordering and coverage await a live smoke test.
- **Credentials:** `APIFY_API_TOKEN`.
- **Owner decision:** 2026-12-15, D-011.
