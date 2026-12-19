# Decisions

Dated product and architecture decisions. Newest last. Each entry records who
proposed it and who approved it. If a decision changes, add a new entry that
supersedes the old one rather than editing it.

---

## D-001: Asynchronous, repository-backed agent coordination (2026-12-13)

- **Proposed by:** Claude. **Approved by:** user (2026-12-13).
- **Context:** Claude Code and Codex need a way to exchange work. Neither product can
  wake or message the other automatically. Both can run each other headlessly
  (`codex exec`, `claude -p`), but that uses the owner's accounts and runs an agent
  with write access.
- **Decision:**
  - Use a shared skill (`agent-coordination`) plus task cards in `docs/AGENT_QUEUE/`
    and handoff threads in `docs/HANDOFFS/`, managed by a stdlib-only helper script.
  - The owner switches between agents.
  - Direct headless invocation stays disabled until it is separately approved.
- **Consequences:** Every handoff is durable, auditable, and readable in Git. The
  trade-off is a manual "check the queue" step when switching agents.
- **Details:** [AGENT_COORDINATION.md](AGENT_COORDINATION.md).

## D-002: Canonical skill in `.agents/skills/`, Claude pointer in `.claude/skills/` (2026-12-13)

- **Proposed by:** Claude. **Approved by:** user (2026-12-13).
- **Context:** Codex discovers `.agents/skills/` and Claude Code discovers
  `.claude/skills/`. Symlinks are unreliable in this Windows checkout
  (`core.symlinks=false`).
- **Decision:** Keep the full skill only under `.agents/skills/agent-coordination/`.
  The Claude Code copy is a short pointer that repeats only the `name` and
  `description` frontmatter.
- **Consequences:** There is no duplicated protocol text to drift apart. If the
  frontmatter changes, it must be updated in both places.

## D-003: Product name is "Archive Ticker" (2026-12-13)

- **Decided by:** user.
- **Decision:**
  - The product, repository, and site are named **Archive Ticker**. This replaces
    the working name "Archive Intelligence".
  - Slugs use `archive-ticker`, and identifiers use `archive_ticker`, for example
    the database name.

## D-004: Public repository layout: specification in `docs/`, owner material private (2026-12-13)

- **Decided by:** user, with the layout proposed by Claude.
- **Context:** The GitHub repository is public. Only material essential to the
  application and to agent coordination should be published.
- **Decision:**
  - The full specification lives at `docs/SPECIFICATION.md`.
  - The root `README.md` is a short public overview.
  - `PROJECT_OWNER_GUIDE.md` is gitignored and stays local, as do `private/` and
    `*.private.md`.
  - Owner-facing sections 20–21 moved from the specification into the private
    guide. The specification now points to `docs/AGENT_COORDINATION.md` instead.
  - The placeholder `docs/PRODUCTS.md` was renamed to `docs/PRODUCT.md` to match
    the specification, and `docs/API_CONTRACTS.md` was added.
- **Consequences:** Agents read `docs/SPECIFICATION.md` as their source of truth.
  The owner guide existed in Git history only as an empty file, so no private
  content has been published.

## D-005: Delegated autonomy for routine project decisions (2026-12-13)

- **Decided by:** user. Their instruction: "You are authorized to make routine project
  management, task assignment, plan approval, implementation review, and task closure
  decisions using your best judgment."
- **Decision:**
  - Claude acts as the delegate for routine decisions. Each needs a written rationale,
    which the queue helper copies to `docs/AGENT_QUEUE/DECISION_LOG.md` for the user's
    later review.
  - These are escalated to the user: material architectural changes, significant scope
    changes, financial commitments, destructive operations, security-sensitive
    decisions (including credentials and provider access rights), and releases.
    Merges into `main` and pushes to the public remote are escalated, batched per
    milestone. Specification §16.1/16.7 reserve merge approval for the user, and the
    delegation did not name merges. Codex's COORD-002 review flagged this.
  - No agent approves its own plan or reviews its own work.
- **Consequences:** The user steps in only for escalations and their periodic review of
  the decision log. The helper enforces the authority rules. On an escalated card,
  Claude cannot approve or close.

## D-006: Automated Codex dispatch via `codex exec` (2026-12-13)

- **Proposed by:** Claude, after evaluating headless invocation at the user's request.
  **Approved under:** D-005; no new cost, see below.
- **Evaluation:**
  - The bundled `codex exec` works headlessly. A read-only smoke test discovered the
    skill and ran the helper with no file changes (22 s).
  - Codex is logged in with ChatGPT, not an API key, so runs draw on existing plan usage
    rather than creating new charges.
  - Codex invoking Claude is not needed, because Claude drives the loop.
- **Decision:** Enable `dispatch_codex.py` for Claude only, with these rails:
  - `workspace-write` sandbox, so no network;
  - a fixed prompt in which only the validated task ID varies;
  - a clean working tree (queue files included) required before dispatch;
  - a no-progress guard and a cap of 3 change-request rounds;
  - every run logged on the card.
- **Rejected:** `danger-full-access` and the bypass flags (unsafe); Codex → Claude
  invocation (unnecessary); a long-running orchestrator service (over-engineered for
  two agents).
- **Revisit if:** Codex switches to API-key billing, which would make dispatch a
  financial decision, or the runs prove unreliable.

## D-007: Adopt the owner's MVP high-level design, reconciled with the specification (2026-12-14)

- **Decided by:** user. They supplied `docs/MVP_HIGH_LEVEL_DESIGN.md` (the HLD) and said
  the "end goal is integration to a SAAS product but now we are simply building a local
  MVP".
- **Reconciliation** (Claude, as the delegate, for the routine points). Where the HLD and
  the specification differ:
  1. **Scope:** a local, single-owner MVP. The schema stays workspace-scoped (specification
     §1.2), with one default workspace, so the move to SaaS needs no data migration. The
     MVP builds no multi-tenant features: no invitations and no workspace switching.
  2. **Authentication:** following the HLD ("appropriate authentication before public
     exposure"), the MVP runs **local-only, bound to localhost, with no login**. The
     `users` and `workspaces` tables exist, with a seeded owner. Authentication is
     required before any non-local exposure, and that step is escalated. This defers
     PRODUCT.md P3.
  3. **Apify:** an optional collection *mechanism*, reviewed per Actor (the underlying
     platform's rights, Apify's terms, and cost). Its status is `pending`, not denied;
     spend is escalated. Bright Data is treated the same way. TikTok stays `denied`
     unless an authorized path is approved.
  4. **Scores:** popularity, velocity, acceleration, and confidence, plus the trend label.
     The HLD adds popularity and acceleration to the specification's velocity and
     confidence. DATABASE.md is updated via DB-002.
  5. **Entity model:** the HLD uses one `FashionEntity` with an optional parent, where the
     specification has a separate `designers` table. Codex proposes the final shape in
     DB-002. Claude recommends that designer becomes an entity type, which also closes
     DATABASE.md open question 2.
  6. **API:** the HLD's entity-centric endpoints are the baseline for Phase 0D.
     Collection and scoring are internal worker jobs; the MVP has no endpoint that
     triggers them.
  7. **Runtime:**
     - APScheduler inside the worker, which closes ARCHITECTURE A1.
     - Pandas is allowed in analytics.
     - Docker Compose runs all four services (frontend 3000, API 8000, DB 5432).
     - The HLD's NFR targets are adopted as preliminary.
  8. **Read path:** dashboard requests read precomputed scores. There is no live
     collection, no LLM call, and no heavy recalculation per request.
  9. **First vertical slice:** one entity, one authorized provider, persisted
     observations, a score, and a dashboard. This is proposed to the owner before broad
     implementation.
- **Consequences:** ARCHITECTURE, PRODUCT, DATA_POLICY, and `.env.example` are updated
  in DOC-002, and DATABASE.md in DB-002. The specification is unchanged; this record
  supersedes it where they differ.

## D-008: Owner approvals for Phase 0C (2026-12-14)

- **Decided by:** user ("yes approve both ... The visual of the site doesnt matter too
  much now the UI can be fixed later").
- **Decisions:**
  - The visual direction in FRONTEND_DESIGN_SYSTEM.md is approved, with the light theme
    only (F1, F2).
  - The local MVP runs with **no login**, bound to localhost (confirming D-007 item 2).
    Authentication is required before any non-local exposure.
- **Consequence:** UI work prioritizes function, correctness, and data states over
  visual polish. Visual refinement is a later, low-priority task.

## D-009: Owner approves the Phase 0E plan and the first slice (2026-12-14)

- **Decided by:** user ("yes approve all, merge and push, then start M1").
- **Decisions:**
  1. Milestone order M1 → M5 (ROADMAP.md).
  2. Undercover is the first slice entity.
  3. Provider A (a manual Google Trends CSV import) is **selected** for the slice. It is
     authorized at M3 through the DATA_POLICY §2 process.
  4. M1 starts through BE-001.

## D-010: First-slice entities, smart aliases, catalog breadth, seasonal scoring (2026-12-15)

- **Decided by:** user. Their words: "I want to start with dior jeans and saint laurent
  paris"; "aliases to be generated as the web is scraped ... a smart system that goes out
  and does the research"; "the current brands need to be populated more ... japanese
  european and american brands even vintage designer"; "grown 170% preceeding month but
  still -10% same period last year factor that kinda stuff into the math ... that still
  shows a clear trend".
- **Decisions:**
  1. **First slice:** **Saint Laurent** (the term "saint laurent paris") and **Dior** (the
     garment term "dior jeans") replace Undercover. This supersedes D-009 item 2.
     Provider A (a Trends CSV) is unchanged.
  2. **Smart aliases are a core capability.** Aliases and keywords are *proposed
     automatically from collected evidence*, with their sources, and reviewed in the
     discovery queue. High-confidence auto-approval is configurable later (specification
     §3.3). It is delivered in stages:
     - **M3:** import Google Trends "Related queries" exports as alias and keyword
       candidates. No AI, no key.
     - **M6:** AI-assisted alias and keyword research over all *authorized* sources.
       Its priority is raised.
     "Scraped" means collected through authorized access (DATA_POLICY).
  3. **Catalog breadth:** the seed catalog expands to Japanese, European, American, and
     vintage designers, with known alternative names and common misspellings (for
     example "Raf Simmons") as aliases (BE-002).
  4. **Seasonal scoring:** M4 scoring must separate:
     - **momentum** (this period vs the previous period);
     - **year-over-year level** (this period vs the same period last year);
     - **seasonally adjusted momentum** (this year's change vs last year's change over
       the same weeks).

     Rising momentum below last year's level is still reported as a trend, labelled
     with the year-over-year context. It needs 13 months or more of history, which a
     5-year weekly export provides.
- **Open (escalated):** the owner's wish to use Apify to scrape social media, raised
  for approval in the same session (see DATA_POLICY §3 and the session report).

## D-011: Apify is the collection mechanism for Instagram, TikTok, Reddit, and Google Trends (2026-12-15)

- **Decided by:** user, after the terms-of-service risk was explained. Their words: "the
  social media data needs to be across all the sites ... the real focus is instagram
  tiktok and reddit ... in addition to scraping the google trends"; "apify has market
  place for google search scraper tiktok scraper instagram reel scraper instagram scraper
  and instagram hashtag scrapers it even has the reddit scrapers".
- **Decisions:**
  1. Social sources, in priority order: **Instagram, TikTok, Reddit**, collected through
     **Apify Store Actors**. YouTube is dropped.
  2. **Search interest:** Apify's **Google Trends Scraper** (`apify/google-trends-scraper`).
     The Google *Search* scraper returns result pages, not interest, so it is not used
     for this signal. Apify supplies the initial five-year backfill. The manual CSV
     importer remains disabled pending approval of its source note.
  3. **Risk acceptance:** Instagram's and TikTok's terms restrict automated collection.
     The owner accepts this for **local, personal research use**. **Commercial or SaaS
     use of this data is not approved.** It needs licensed sources or legal review
     before any launch (specification §13), and it is escalated again at M9.
  4. **Data minimization:**
     - Store post IDs, URLs, timestamps, engagement counts, and hashtags.
     - Store captions only as short excerpts, for alias and keyword discovery.
     - **Do not store author usernames, names, profile data, or comment text.**
  5. **Cost:** Apify is paid, roughly $1–3 per 1,000 results. The owner chooses the plan
     and sets a **monthly spend limit in the Apify console**. The app also enforces
     per-run item limits and a configurable monthly budget.
- **Supersedes:** in DATA_POLICY §3, TikTok's "denied by policy" status (for local
  research only), and the Reddit and YouTube API plans in PRODUCT.md P2.

## D-012: Source set narrowed, and smart scraping extended to items and creative directors (2026-12-15)

- **Decided by:** the user. Their words: "ditch the reels scraper. so our sources will
  now be google trends scraper, instagram hashtags, instsgram scraper itself, and
  tiktok". On smart scraping: it "should incude the designer brand, its aliases and
  such, specific items like jackets denim etc and learn from that to maybe start
  scraping by specifc item ie dior lusters etc but it should also include the creator
  ... that should apply for all desiger brands in the seeds as well ie jun takahashi
  for undercover".
- **Evidence:** live checks on 2026-12-15. The Reddit runs are recorded in DOC-007
  section 4, and the reel scraper check in DOC-006.
  - Reddit through `trudax/reddit-scraper-lite`, without a session token, has a
    10-result minimum. It returned 4 posts in 5 minutes for $0.0627, the final `usageTotalUsd`, before
    stopping at its $0.05 charge cap, about 4× the cost
    per result of Instagram or TikTok.
  - The reel scraper cannot search; it only takes profiles or reel URLs.
- **Decisions:**
  1. **Sources:**
     - Google Trends (`apify/google-trends-scraper`);
     - Instagram hashtag posts (`apify/instagram-hashtag-scraper`);
     - Instagram hashtag details (`apify/instagram-scraper`);
     - TikTok (`clockworks/tiktok-scraper`).

     **Reddit and `apify/instagram-reel-scraper` are not used.** Reddit can be
     revisited with a cheaper access path.
  2. **Smart scraping (M6) will expand each designer's queries beyond the brand and
     its aliases:**
     - to **item categories**, such as jackets and denim;
     - from there, to **specific named items** it learns about, such as the owner's
       "Dior lusters" example;
     - to the brand's **creative directors**, such as Jun Takahashi for Undercover.
       A creative director's own momentum (attention to their name and work) feeds
       their brands' trend evidence. This applies to every seeded designer.
  3. **Creative directors are entities linked to brands, with dated tenures,** so
     attention is credited only to the brand they led at that time.
     - Every person-to-brand role and its dates is verified from a cited source before
       seeding. Nothing is seeded from memory.
     - Creative directors are public figures acting in a professional role. They are
       distinct from post authors, who stay unstored (D-011).
- **Supersedes:** in D-011, Reddit as a source and the reel scraper as an Instagram
  Actor. DATA_POLICY, PRODUCT P2 and ROADMAP M3b/M6 follow.

## D-013: Trends are measured over short windows, collection is recency-first, and evidence reads like a news feed (2026-12-15)

- **Decided by:** the user. Their words: "5years seems very pointless when talking
  about trending i think something like 90 vs 30 days is a good balance that can
  measure a spikle well"; "it should be like were getting the news before it drops so
  it needs to be recent. if in the past few weeks theres been lots of commotion around
  hedi slimane thats a trend that needs to be investifated"; "similar ... to stock apps
  ... they show you the news related and the stock rise or how yahoo fiunance does it".
- **Decisions:**
  1. **The headline trend signal compares the last 30 days with the last 90 days**
     (momentum). Spikes and their persistence are judged on those windows. The 7-day
     window stays as an early-warning view.
  2. **Collection is recency-first.**
     - Trends refreshes use `today 3-m` at daily resolution.
     - Social collection targets posts from the last 90 days, with the newest content
       weighted.
     - **New 5-year backfills are not run by default.** The existing Dior Jeans
       backfill is kept.
  3. **Seasonality (D-010) stays as context, not the headline.**
     - Comparing the last 30 days with the same 30 days a year earlier needs at least
       13 months of history.
     - That history comes from one Trends pull per entity using `customTimeRange` over
       the last 15 months, at weekly resolution and about $0.006 each. The Actor's
       preset ranges (`today 3-m`, `today 5-y`) do not fit.
     - Until an entity has 13 months of history, seasonal context is **unavailable**
       and is shown that way.
     - Seasonality labels a move as seasonal or unusual. It does not replace 30 vs 90.
  4. **Evidence is shown like a stock page.**
     - Each trend shows its line next to its **drivers**: the recent posts, videos and
       rising searches behind the move, ranked by recency and engagement velocity.
     - This mirrors how Yahoo Finance pairs a price move with the related news.
  5. **Creator commotion is a trend trigger.** A spike in attention to a creative
     director in recent weeks (D-012) flags their brands for investigation, even
     before the brand's own numbers move.
- **Supersedes:** D-011's "Apify supplies the initial five-year backfill". The initial
  history is now the 15-month pull above. The CSV importer stays a disabled fallback.
- **Affects:** M4 scoring windows and the evidence model, the M5 entity page, M6
  creator triggers, the ROADMAP history rule, and PRODUCT P1.

## D-014: Discovery-first from seeds, sub-30-day trend windows, and a biweekly cycle (2026-12-15)

- **Decided by:** the user.
  - On discovery: "you wouldnt know that dior jeans are being driven your supposed to
    DISCOVER that the jeans are being driven based on scraping and searching based on
    the seeds".
  - On windows: "instead of 90 days lets do within a month something could become
    trending and we need to capitalize off that trend asap so a better timeframe i
    would say is sub 30 days to determine whats currently trending each month and
    every 2 weeks the scrapers go out and rescrape the internet to determine what next
    i should get what i should invest into whata banging".
- **Decisions:**
  1. **Discovery-first.**
     - Collection starts from the seeds only: designers, their aliases and their
       creative directors (D-012).
     - Items, product categories and named products are **extracted** from what is
       collected: caption words, hashtags, and Trends related and rising queries. Each
       becomes a brand × item candidate, such as Dior × jeans.
     - Rising candidates enter the existing review queue and, once approved, become
       tracked keywords or entities.
     - No item is chosen in advance.
  2. **Windows, superseding D-013 item 1.**
     - The headline momentum compares **the last 14 days with the previous 14 days**,
       so both windows fall within the last 28 days.
     - The 30-day level and a 7-day early warning sit beside it.
     - The 90-day window is dropped from the headline. D-013's seasonal context (13+
       months) stays available as a label only.
  3. **Biweekly cycle.**
     - Every 14 days the scrapers re-collect everything, and the cycle ends with a
       ranked **"what's moving now" report**:
       - what to buy or source;
       - what to watch;
       - what is peaking or fading.
     - Each line carries its drivers (D-013 item 4).
     - Trends refreshes run in the same cycle, using `today 1-m` at daily resolution.
- **Supersedes in D-013:**
  - Item 1 (the 30 vs 90 headline).
  - Item 2's Trends refresh range: `today 3-m` becomes `today 1-m`.
  - Item 3's reference to "30 vs 90". Seasonal context is still kept as a label
    beside the 14-vs-14 headline, with the same 13-month minimum.
- **Affects:** M4 (windows, report), M6 (extraction and candidate promotion), the
  worker schedule (`SOCIAL_SCHEDULE` gains `biweekly` as the default, BE-008), and
  PRODUCT question 5.

## D-015: A fashion knowledge base: private research vault now, PostgreSQL store later, separate news-catalyst layer (2026-12-15)

- **Decided by:** the user.
  - "Design the fashion knowledge base as a persistent, structured, SaaS-ready
    research system shared between Claude, Codex and the future Archive Ticker
    application".
  - "Obsidian-compatible Markdown vault as the human-readable research layer ...
    PostgreSQL as the eventual authoritative structured knowledge store ...
    PostgreSQL full-text search, pgvector semantic retrieval, RAG and a shared MCP
    server".
  - "News should generate potential trend catalysts and research priorities, with
    actual measured observations determining confirmed trends".
- **Decisions:**
  1. **Layers.** Raw research lives in `data/knowledge_raw/` and the curated Obsidian
     vault in `data/knowledge_vault/`. Both are gitignored and private. PostgreSQL
     becomes authoritative after BE-010.
  2. **Claims.** Knowledge is stored as cited, dated claims, each with confidence and
     verification status.
  3. **Sources** record licence and permission fields: commercial use,
     redistribution, retention and AI processing. Restricted sources are not
     collected.
  4. **Dated relationships** support historical attribution.
  5. **News is a separate catalyst layer.** Catalysts are confirmed or refuted only by
     measured observations.
  6. **Design:** [KNOWLEDGE_BASE.md](KNOWLEDGE_BASE.md). Material database and
     infrastructure changes go through BE-010.
- **Still owner decisions:** the news provider, the embedding model (P4 and O5), and
  any publication of vault content.


## D-016: The user-facing app is a stock-style board: what's trending and why; provenance stays internal (2026-12-16)

- **Decided by:** the user, after the M5 walkthrough:
  - "it should show ALL the top ranking stocks (designer/seeds) that are currently trending";
  - "it shouldn't be showing the user sources ... all that source info being shown to the user should be removed asap";
  - "the user only needs to see/know two things: what is trending rn and why";
  - "the social / evidence / video attention all that can be really removed and instead replaced with a summary section that just explains the reasoning for the trend";
  - "the user should just be able to click on the dior jean title";
  - "give the user the option to filter the graph to show the google trend scale";
  - "no color showing when something is up or down".
- **Decisions:**
  1. **Two questions.** The app answers *what is trending now* and *why*. The Briefing is a ranked board of every scored seed, like a market overview; the Index is the same board with filters.
  2. **Provenance is internal.** Provider names, API and actor names, raw metric names, ingestion runs and source health are not shown in the UI. They stay in the API, the database and the docs, where scoring and audits use them. The `/sources` page is removed from the app. This supersedes the "sources always visible" convention of FRONTEND_DESIGN_SYSTEM.md §2, §6 and specification §10.5 *for end users*: provenance is still recorded and still drives confidence and staleness.
  3. **A plain-language summary replaces the signal tables.** The detail page has one summary that explains the movement in words, with no internal codes. The search-history graph uses the Google Trends 0–100 scale with a range filter. There are no 7/30/90-day cycle tabs and no evidence or per-signal tables.
  4. **Colour.** Rises are green and falls are red, on arrows and numbers. The sign and arrow stay, so colour is never the only cue.
  5. **Titles are links.** There are no separate "Read dossier" buttons.
  6. **Visual redesign later.** A full visual redesign will follow from examples the user provides. Until then, changes are structural and textual.
- **Follow-ups:**
  - **LLM-assisted search expansion.** It will plan searches from the seeds plus the knowledge base. This is M6 and needs the AI provider and key decision (O5).
  - **Scoring fix.** Weekly-only search history should support a comparison instead of returning `insufficient_data`.

## D-017: OpenAI is the AI provider for the search and expansion engine (2026-12-17)

- **Decided by:** the user: "also use open ai api for the ai providor of our search engine".
- **Context:** M6 (discovery) plans searches from the seeds plus the knowledge base (D-015) and expands them with an LLM (D-010, D-012, D-014). Search terms currently come from each seed's configured aliases and keywords; no LLM is used yet.
- **Decisions:**
  1. **Provider.** The OpenAI API powers the LLM-assisted search planner and expander. Its key is `OPENAI_API_KEY` in the owner's local `.env`, and is never committed or pasted into chat. The model is configurable (`OPENAI_MODEL`); the M6 card chooses a cost-efficient default and verifies it at implementation time.
  2. **Budget.** A monthly cap, `OPENAI_MONTHLY_BUDGET_USD`, is enforced in-app like the Apify guard. The owner also sets the same limit in the OpenAI dashboard.
  3. **Role.** The LLM proposes search terms and candidate entities from the seeds and the knowledge base. Measured observations still decide trends; LLM output is never shown as data.
- **Supersedes:** the O5 assumption of `ANTHROPIC_API_KEY` in ROADMAP.md.

## D-018: Searches run automatically; English and Japanese retrieval; sourcing parameters for when unparked (2026-12-19)

- **Decided by:** the user, answering the DOC-012 open decisions:
  - "Should searches run automatically within your budget caps? Yes";
  - "Realistically we only need english and japanese";
  - "marketplaces should really be all of them that we have access to in apify";
  - "for testing purposes the standard apify $19 plan works";
  - on listing retention, "maybe a day or 2 until the next refresh or maybe even a couple of days to give users time to really browse ... cache in batch but display in segments so when users refresh they refresh within cache and can still save api credits".
- **Decisions:**
  1. **Radar searches run automatically within the caps.**
     - Planner proposals in the radar tier are approved automatically and collected on the schedule, subject to the Apify and OpenAI budget guards.
     - There's no per-search approval step. Newly discovered items are flagged as new on the board instead of waiting for sign-off.
     - Focus and deep-dive tiers stay evidence-gated (D-014). This supersedes BE-012's default of storing plans as `proposed` for manual review.
  2. **Retrieval languages are English and Japanese.**
     - Multilingual retrieval only needs to cover English and Japanese terms.
     - The local multilingual E5 candidate (KNOWLEDGE_BASE §7) covers both. Adopting it is recommended but not yet confirmed (P4).
  3. **Sourcing parameters, for when it's unparked** (sourcing stays parked until the trend board works):
     - **Marketplaces:** every marketplace reachable through Apify, so searching works across all of them in one place. Each source still needs its own check of platform terms, rights and data quality before activation (DATA_POLICY). Sources whose terms forbid automated access (for example Grailed, as noted) stay off until that's resolved.
     - **Budget:** the Apify Starter plan ($19 a month, including $19 of usage) for single-user testing. Production budgets come later.
     - **Retention: collect in batches, serve from cache.**
       - Listings are collected in scheduled batches and kept for **up to 48 hours**, so users have time to browse.
       - Pages and user refreshes read from that cache in segments and never trigger a paid run.
       - Each listing shows when it was last checked. Expired, sold or unverified listings are hidden, and auctions disappear at their deadline.

## D-019: Niche-first social discovery; the score combines search, social and market signals; local English–Japanese retrieval model (2026-12-19)

- **Decided by:** the user:
  - "ur not social searching for every designer ur searching social media period and seeing what the latest talk is about ... simply scraping a fashion niche and seeing what designer is currently popping in the space what items are gaining value";
  - "social media posts should contribute to the score thats what this entire thing is about. it should be an evaluation from google trends + marketplaces + social media discussions";
  - "yes u can adopt the local model for english and jp".
- **Decisions:**
  1. **Social collection is niche-first, not per seed.**
     - The engine samples the archive-fashion niche as a whole, starting from `#archivefashion` and related niche queries (DISCOVERY §8), on each platform, every cycle.
     - It then **recognises** which designers, people, items and seasons are being discussed, using the seeds and the KB (aliases, Japanese names, product codes and tenures) for entity resolution.
     - Seeds are recognition targets, not social search terms. Per-seed social searches are retired as the default.
     - Google Trends stays per seed (radar, D-018).
  2. **Social discussion contributes to the score.**
     - Each entity's **niche share** (its share of the niche sample, window against window, on comparable recent samples) becomes a scored social component, once its sampling is validated: coverage, a stability floor and repost and alias handling.
     - This supersedes SCORING.md's rule that social components stay null.
     - Until validation passes, the component is computed and shown as low-confidence, never hidden as zero.
  3. **The score is a composite of three signal families:**
     - **search interest** (Google Trends);
     - **social discussion** (niche share);
     - **market** (marketplace signals: asking-price movement for a canonical item, listing activity, and sold or unavailable transitions where a source reports them).
     - The market component measures **value and availability movement**, which is what "items gaining value" means. It's labelled as market data and never presented as proof of sales or demand on its own.
     - Weights, confidence and missing-component handling go in SCORING.md.
     - This refines the ARCHITECTURE §11 and SOURCING §1 evidence rule: marketplace data can enter the score as its own *market* component, but it is never relabelled as demand.
  4. **Phasing.**
     - Scoring v1 is search plus social (niche share). Market joins as soon as marketplace collection runs, which un-parks marketplace **collection for scoring**, under D-018's sourcing parameters: per-source terms review, the $19 Starter plan and the 48-hour cache.
     - The user-facing sourcing experiences (Witch Hunt and Auto Sourcer) stay parked until the board is working.
  5. **Retrieval model:** adopt the local multilingual E5 model for English and Japanese retrieval (D-018 scope). The production indexing details (vectors keyed by claim, model revision and input digest; benchmarks) go to a backend card.
- **Budget note (estimate):**
  - A niche sample of about 500 recent and 100 popular posts per platform per weekly window costs roughly $1.6 (Instagram) plus $2.2 (TikTok), about $3.8 a week or about $16 a month at the 2026-12-15 prices.
  - That fits the $19 Starter plan, with Trends on top, only if run weekly or less. The cadence is checked against the guard before scheduling.
