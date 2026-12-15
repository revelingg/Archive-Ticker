# Google Trends: manual CSV export (`trends_csv`)

> **Status:** pending · Last reviewed: 2026-12-15 (DOC-004). Awaiting the owner's approval (DATA_POLICY §2).

- **Official docs and access method:** Google Trends website (trends.google.com) →
  Explore → the download icon on "Interest over time" (and "Related queries"). The owner
  exports manually and drops the files into the local, gitignored `data/imports/trends_csv/`
  folder. No automated access to Google. The official API (owner action O1) can
  replace this later, under its own note.
- **Eligibility:** none. Anyone can use the website. The exports are made by the owner.
- **Fields and meaning:**
  - "Interest over time": `Time` plus one column per search term. Each value is an
    **index from 0 to 100, relative to the highest point in that export** (100 = peak).
  - `signal_family = search_interest`, `value_nature = normalized`, unit `index`.
  - "Related queries" (top and rising): related search terms, with a relative or
    percentage score. These are **discovery candidates** (aliases and keywords), not
    measurements.
- **Observed, sampled, estimated, or normalized:** **normalized** and **sampled**.
  Google samples searches, so small terms are noisy.
  - **A value of 0 means "not enough data", not "zero interest."** It is stored as
    `quality_status = insufficient` with a null value, never as a measured 0.
  - Example: the owner's 30-day "saint laurent paris" export has 11 zeros in its first
    15 days. Read as real zeros, the term grew about +77%. Read correctly, as gaps,
    there is no reliable trend in that window.
- **Comparability:**
  - Each export is scaled to **its own** peak, so values from different exports are
    **not** comparable. Each export is one comparison group (ROADMAP M3 mapping).
  - Terms exported **together** (up to 5) share one scale, so an entity's aliases can be
    combined when they are exported together.
  - Granularity depends on the range: hourly or 4-hourly for 1–7 days, daily up to
    about 9 months, weekly for 1–5 years.
  - A **year-over-year comparison needs at least 13 months of history**, so a 5-year
    (weekly) export is needed.
  - Intraday exports show a strong daily cycle. In the owner's 7-day "dior jeans"
    export, 04–08Z averages about 70 and 12–20Z about 30. These series are aggregated
    to daily before scoring.
- **Historical coverage and refresh frequency:** up to 2004 for weekly data.
  Refreshing is manual: the owner re-exports. Freshness is shown as stale accordingly.
- **Rate limits and quotas:** none for the owner exporting manually. There is no
  automated access to Google's website.
- **Cost:** free.
- **Commercial-use rights:** **unknown, pending verification** of the Google Terms of
  Service that apply to Trends data. Neither personal-research reuse nor commercial
  redistribution has been verified against Google's terms yet. A commercial SaaS needs
  **legal review before launch** (specification §13). Raw export files are kept local
  and are **not committed** to the public repository.
- **Retention, deletion, attribution, and redistribution:** the files stay local.
  Derived observations stay in the local database. Attribute "Google Trends" in the UI
  wherever these values are shown.
- **May the content be sent to an AI provider?** **Unknown, pending verification.**
  The content is non-personal search terms, but being public and non-personal does not
  by itself establish reuse rights (DATA_POLICY §1, §5). No AI transfer happens until
  this is verified and recorded here.
- **Personal data involved:** none.
- **Known gaps and failure modes:**
  - zeros meaning insufficient data;
  - different scales across exports;
  - small terms are noisy;
  - granularity changes with the date range;
  - a manual refresh can be forgotten (staleness is shown);
  - terms are matched by exact text, so aliases matter: "saint laurent paris", "slp",
    and "ysl" are separate searches.
- **Credentials needed:** none.
- **Owner decision:** *(pending)*
