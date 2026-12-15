# Product

> **Status:** Draft v1 · Last reviewed: 2026-12-14 (DOC-002). This document condenses
> [SPECIFICATION.md](SPECIFICATION.md) §1–3, §10, and §17. Where they differ, the
> specification wins until this document is updated through a decision record.

## 1. What Archive Ticker is

A market-intelligence terminal for designer and archive fashion. Archive Ticker
collects **permitted** search, discussion, video, editorial, and marketplace signals.
It organizes them by designer, collection, garment, aesthetic, and keyword, and
measures how those signals change over time. That shows what is gaining attention,
how fast, how reliable the evidence is, and whether there may be a resale
opportunity.

The goal is **not** to show what is popular. It is to surface what is
*accelerating*, with evidence.

## 2. Who it is for

| User | Need | Release |
|---|---|---|
| **Primary:** an archive and designer fashion reseller (the owner) | Spot rising demand before it is mainstream: what to research, source, watch, or avoid | **Local MVP**: single owner, runs on their machine, no login (D-007) |
| Small resale teams and researchers | Shared workspaces and watchlists | After the MVP. The data model is ready from day one |
| Paying SaaS customers | Subscription access | Out of scope until later (§2.2) |

## 3. Questions the product must answer

1. Which designers, collections, garments, and aesthetics are gaining attention?
2. Which are **accelerating**, rather than merely popular?
3. What evidence supports each trend, and from which signal family (search,
   discussion, video, editorial, marketplace supply, marketplace demand)?
4. Which newly discovered keywords or designers should be monitored?
5. How has a trend moved over 7, 30, and 90 days?
6. What should the reseller investigate, source, watch, or avoid?

## 4. Principles (non-negotiable)

- **Evidence before AI conclusions.** AI may extract, classify, propose, and
  summarize. It never invents measurements, citations, or evidence.
- **History is never overwritten.** Every collection creates dated observations.
- **Every metric carries provenance:** its source, collection time, method, unit, and
  limitations.
- **Signals stay separate.** Search interest ≠ discussion ≠ views ≠ saves ≠ listings ≠
  completed sales ≠ prices. A composite score may summarize them, but the parts
  stay visible.
- **Missing is not zero.** An unavailable source is shown as missing, never as no
  interest.
- **Authorized data only.** Public visibility is not permission (see
  [DATA_POLICY.md](DATA_POLICY.md)).
- **Four scores, kept separate:** *popularity* (current level), *velocity* (rate of
  change), *acceleration* (change in velocity), and *confidence* (strength of the
  evidence), plus a trend label (D-007). A fast trend can have weak evidence; every
  score is shown.
- **Scores are estimates**, not predictions of demand or profit.
- **Fixtures are labelled.** Mock data is never presented as real.
- **Modular monolith.** Losing one provider never breaks the app.

## 5. Core user workflows

| # | Workflow | Steps | Main screens |
|---|---|---|---|
| W1 | **Morning briefing** | Open the overview. See the lead trend, the most accelerated and highest-confidence trends, newly discovered entities, watchlist alerts, and source freshness | Overview |
| W2 | **Investigate a trend** | Open a trend dossier. Read the summary. Compare the source-by-source series. Read the evidence (links, dates). Check the methodology and missing sources | Trend index → Trend detail |
| W3 | **Research a designer** | Open a designer profile. See collections, garment families, rising terms, attention history, and pending discoveries. Add it to a watchlist | Designers → Designer detail |
| W4 | **Review discoveries** | Work through candidate keywords and designers with their supporting evidence. Approve, reject, edit, merge, or link each one to an existing entity | Discovery queue |
| W5 | **Monitor** | Keep watchlists and receive in-app alerts. Alerts fire on velocity thresholds, velocity jumps, confidence becoming high, new related keywords, or stale sources | Watchlists, Alerts |
| W6 | **Seed and curate** | Add a designer and its aliases and seed keywords. The system begins collecting for it | Designers (create), Keywords |
| W7 | **Check data health** | See each provider's status (healthy, delayed, rate-limited, failed, disabled), its last successful run, and any errors | Sources / health |

## 6. MVP scope

**In the MVP** (specification §2.1):

- Responsive dashboard.
- A workspace-scoped data model ready for SaaS. The local MVP has one owner and **no
  login**; authentication comes before any non-local exposure (D-007).
- Designers with aliases; fashion entities and their relationships; keywords.
- Keyword and designer discovery queue.
- Modular provider adapters, with **at least one search-interest collector and one
  discussion or content collector**, subject to provider approval.
- Historical observations in PostgreSQL.
- Transparent, versioned popularity, velocity, acceleration, and confidence scores
  (D-007).
- Trend and designer detail pages, watchlists, and basic in-app alerts.
- Scheduled background collection; logs, retries, provider health, and tests.
- Seed data for the initial designers (specification §3.1).

**Not yet** (specification §2.2):

- Billing, tiers, or Stripe.
- Mobile apps.
- Multi-agent AI orchestration or custom ML models.
- Price prediction presented as fact.
- Automated purchasing.
- Unrestricted scraping.
- A hand-built fashion encyclopedia.
- Microservices or Kubernetes.
- Recommendation engines built before reliable history exists.
- Email alerts (in-app first).

## 7. MVP success criteria

The MVP is done when all of these hold:

- A user can add a designer and seed keywords.
- A permitted source is collected on a schedule, without the dashboard open.
- Each run creates dated observations.
- A historical chart displays them.
- A new keyword is discovered and queued with its evidence.
- A trend score is calculated **from real observations** and explained.
- Users can filter trends and save a watchlist.
- A failing provider does not affect the rest of the system.
- A new developer can clone the repo, configure it, and run it from the docs.

## 8. Taxonomy (summary)

- **Entity types:** designer, collection, garment, product_model, silhouette,
  aesthetic, material, collaboration, person, keyword.
- **Categories:** outerwear, leather jacket, denim, trousers, footwear, bags,
  accessories, tops, knitwear, jewelry, eyewear, runway/collection, aesthetic/style.
- **Relationships** are stored explicitly (for example, Jun Takahashi → founder of
  Undercover), not inferred from text alone.
- **Canonical names stay separate from aliases.** For example, `Number (N)ine` has
  the aliases `Number Nine` and `N(N)`.

The schema is in [DATABASE.md](DATABASE.md).

## 9. Open product decisions (need the owner)

What the owner has to do outside the code (API applications, keys) is tracked in
[ROADMAP.md](ROADMAP.md) under **Owner actions**.


| # | Decision | Why it matters | Claude's recommendation |
|---|---|---|---|
| P1 | **First search-interest source.** The Google Trends API is an alpha with limited tester access. | MVP item 8 needs a search-interest collector | Apply for Google Trends API access now; it is free but needs your account. Meanwhile, build the adapter and use **manual CSV import** from trends.google.com for development, clearly labelled. |
| P2 | **First discussion/content source** | MVP item 8 needs one | Start with **editorial RSS feeds**, but each feed is collected only after its publisher's terms have been reviewed in a source note and you have approved it (see [DATA_POLICY.md](DATA_POLICY.md) §2). Feeds are often free to read, but reuse rights, attribution, and excerpt limits vary by publisher. Next, the Reddit Data API: it needs registration, and commercial use needs Reddit's agreement. Third, the YouTube Data API: official, with quota limits. Costs and terms for each are confirmed in its source note before approval. **Apify** Actors are an optional mechanism for sources with no direct API: each Actor is reviewed like a source, and any spend is yours to approve (D-007). |
| P3 | **Authentication approach** | Security-sensitive; some options are paid | **Deferred (D-007):** the local MVP has no login and is bound to localhost. Decide before any non-local exposure or SaaS step. |
| P4 | **AI provider for classification** | Paid API (Phase 3) | Anthropic API, cost-capped, behind a service interface. *Decide at Phase 3.* |
| P5 | **Hosting** | Paid (Phase 7) | Defer. Local Docker until Phase 7. |
