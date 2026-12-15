# Data policy

> **Status:** Draft v1 · Last reviewed: 2026-12-14 (DOC-002). Claude coordinates this document and
> Codex validates its technical handling (specification §16.3). It condenses
> [SPECIFICATION.md](SPECIFICATION.md) §4, §5, §6.1, §13, and §24.5. **No provider
> is approved yet.** Enabling a provider is a security- and rights-sensitive decision
> that is always escalated to the owner (decision D-005).

## 1. Ground rules

1. **Authorized access only:** official APIs, licensed feeds, RSS, or
   publisher-approved access. Public visibility is **not** permission to collect or
   reuse.
2. **Never bypass** CAPTCHAs, logins, paywalls, rate limits, or technical
   restrictions. Never collect private or restricted content.
3. **A vendor's ability to retrieve data is not a right to use it.** Collection
   vendors such as Apify Actors or Bright Data are an optional *mechanism* (D-007).
   Each Actor or dataset is reviewed like a source: the underlying platform's terms,
   the vendor's terms, commercial rights, and cost. Spend is escalated to the owner.
4. **Collect the minimum.** Store only the fields the product needs. Avoid personal
   and sensitive data.
5. **Respect** each provider's terms, attribution, retention, deletion, and
   redistribution rules. Internal analytics are kept separate from any future
   redistribution to SaaS customers.
6. **Legal review** happens before any commercial launch.

## 2. Provider approval

A provider's **approval status** (`data_sources.approval_status` in
[DATABASE.md](DATABASE.md)) is one of:

- `pending` (the default)
- `approved` (by the owner)
- `denied`
- `revoked`

`enabled` is a separate switch, and it may be true **only** when the status is
`approved`. "Disabled by policy" below means `denied`. Operational health (healthy,
delayed, rate-limited, failing) is separate again. It describes how collection is
going, not whether collection is allowed.

1. **Source note.** Claude or Codex writes `docs/data-sources/<provider>.md`, covering
   every item of the onboarding checklist in specification §4.2 and §24.5: official
   documentation, access method and eligibility, fields, historical coverage, rate
   limits, cost, commercial-use rights, retention, attribution, redistribution, AI-use
   permission, whether values are observed, sampled, estimated, or normalized, and
   known gaps.
2. **Escalation.** The source note goes to the owner as an escalation. Only the owner
   approves, because approval involves access rights, sometimes cost, and always
   credentials.
3. **Register.** On approval, the register below is updated with the date and the
   owner's decision. The decision is also recorded in [DECISIONS.md](DECISIONS.md).
4. **Configuration.** Only then may the adapter's enable flag be set. Credentials are
   entered by the owner into `.env` and are never written in files, handoffs, or logs.

## 3. Provider register

| Provider | Signal family | Access path | Status | Notes |
|---|---|---|---|---|
| Google Trends | Search interest (relative index) | Official Trends API: alpha, tester access only | **pending**: the owner must apply | A relative, normalized measure; never search volume. Use documented comparison groups and baselines (specification §4.1A). **Manual CSV export** from trends.google.com, for development: the values are relative within that export's query set and time range. Label them `manual_import` and record the comparison group. The **API's** semantics are to be documented in its source note before approval |
| Editorial RSS feeds | Editorial attention | Publisher RSS | **pending**: per-feed review | Store metadata, links, and only short excerpts where allowed. Never full articles; no training corpus |
| Reddit | Social discussion | Reddit Data API, with app registration | **pending** | Rate limits, attribution, and retention or deletion obligations. Commercial use requires Reddit's agreement |
| YouTube | Video attention | YouTube Data API v3 | **pending** | Quota-bound. Views are not unique interested people; store snapshots, never just lifetime counts |
| Pinterest | Visual discovery | Pinterest Trends / developer API | **pending** | Saves and engagement may be unavailable; never estimate them |
| Instagram | Social discussion | Graph API (permissioned) | **pending** | Not a general public-content API. No unofficial scrapers |
| eBay | Marketplace supply / demand | eBay developer APIs | **pending** | Active listings ≠ sales; asking price ≠ sold price |
| Grailed, Depop | Marketplace | Partnership or license only | **pending** | No scraping |
| TikTok | Social / video | Research API (restricted) or a licensed feed | **denied** (by policy) | Its terms prohibit automated extraction without written approval. Feature flag stays off (`TIKTOK_PROVIDER_ENABLED=false`) |
| Apify Actors / Bright Data | (collection vendors) | Paid vendor runs or datasets | **pending**: per Actor or dataset | Approval covers both the vendor and the underlying platform's rights. An Actor that targets TikTok inherits TikTok's `denied` status |

## 4. Metric semantics

Every observation records its **signal family** and an **exact metric name**.
Different metrics are never merged into a generic "mentions" count.

| Signal family | Example metrics | Can indicate | Cannot be treated as |
|---|---|---|---|
| Search interest | `trends_interest_index` (relative; the scale depends on the access method and comparison group) | Information-seeking | An absolute search count, or comparable across separately normalized series |
| Visual discovery | `pin_save_count` (if available) | Saved inspiration | Demand, when saves are not exposed |
| Social discussion | `reddit_post_count`, `reddit_comment_count` | People referencing an item | Sentiment. Mentions may be ironic or promotional |
| Video attention | `youtube_view_count_delta` | Audience attention over a window | Unique buyers |
| Editorial attention | `editorial_mention_count` | Industry attention | Consumer demand |
| Marketplace supply | `active_listing_count`, `median_ask_price` | What sellers offer | Demand or realized prices |
| Marketplace demand | `completed_sale_count`, `median_sold_price` | Purchasing | Anything, unless it comes from a legitimate sold-data source |

The metric names above are illustrative. The canonical list lives with the schema in
[DATABASE.md](DATABASE.md) once it is defined.

**Each observation keeps** (specification §4.1.1):

- source and provider;
- signal family and metric;
- entity or keyword;
- value, unit, and method;
- source event time;
- collection time;
- geography and language;
- canonical URL or source ID, where permitted;
- a value nature: `raw`, `sampled`, `estimated`, `normalized`, or `ai_derived`;
- data-quality and coverage notes.

**Missing data:** "Zero", "unknown", "unavailable", and "insufficient observations"
are four different states. They are stored and displayed differently. A disabled or
failing provider never produces zeros.

## 5. AI use of collected data

- AI may extract, classify, link, propose, and summarize. It never invents values,
  citations, or evidence (specification §5).
- Send the AI provider only the text the source's terms allow to be processed, and no
  secrets or unnecessary personal data.
- Store the model name, prompt version, timestamp, and evidence IDs with every AI
  output. Do not store chain-of-thought.
- AI processing is optional. An AI outage never blocks ingestion.

## 6. Personal data and retention

- **Personal data held:**
  - User accounts: email, password hash, and workspace membership.
  - Source author identifiers: only when a provider permits it **and** the product
    needs it. Prefer not to store handles.
- **Retention:** per provider, as recorded in its source note. When a provider requires
  deletion (for example, deleted Reddit content), the raw record and its excerpt are
  removed or redacted. Derived aggregate observations are kept only if the provider's
  terms allow it.
- **Logs** never contain tokens, keys, passwords, or full sensitive payloads.

## 7. Fixture, seed, and test data

- **Seed catalog data** (designers and aliases from specification §3.1) is real
  reference data, labelled `origin = seed`.
- **Fixture and mock data** is allowed only in tests and in clearly labelled
  development or demo states. It never appears as live metrics. The UI shows a
  visible "fixture data" marker.
- **Synthetic data** in tests is marked as test data (specification §17, Phase 4).
