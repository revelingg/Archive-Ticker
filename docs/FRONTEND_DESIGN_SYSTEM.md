# Frontend design system

> **Status:** v1, approved by the owner (D-008); the visual polish can change later · Last reviewed: 2026-12-14 (FE-001).
> Owner: Claude. It implements [SPECIFICATION.md](SPECIFICATION.md)
> §10, §10.5, and §24.2, and [MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md). The
> data each component needs feeds [API_CONTRACTS.md](API_CONTRACTS.md) in Phase 0D.

## 1. Reference analysis: collectedbydan.com

Inspected 2026-12-14 from the page source and the theme stylesheet (`styles.min.css`). It
was not checked visually, so composition was read from the markup, not a screenshot.

| Aspect | Observed |
|---|---|
| Platform / theme | Shopify, custom theme "Archive Brutalist Monochrome" (Tailwind-based) |
| Display type | **Archivo, weight 800**. Large scale: `heading-2xl` 76.25px, `xl` 61px, `lg` 48.8px. Very tight tracking (−0.065em) |
| Body type | **IBM Plex Sans 400**, 14px. Paragraph sizes from 11.5px to 16.5px. A system monospace stack is defined |
| Labels | Buttons, filters, and links are `text-xs uppercase tracking-[0.14em]`. Letter-spacing values range 0.1–0.2em |
| Color | Monochrome: ink `#0D0D0D`, surface `#F5F5F5` and white, accent `#5C5C5C`, rules `#e5e7eb`. No brand color |
| Shape | `--radius-card: 0`, `--radius-button: 0`, `--radius-input: 0`. Square corners and no decorative shadows |
| Layout | 12-column grid (`md:grid-cols-12`), with 3- and 4-column product grids. Images are mostly **3:4 portrait** (18 uses), with some 4:3 and video |
| Motion | `motion-safe` everywhere. A pressed button scales to 0.97. Easing `cubic-bezier(0.16,1,0.3,1)`, 125–300ms. Drawers fade and slide |
| IA | A minimal nav (Home, Catalog, Readings, Contact). Sections have plain editorial names ("Personal Favorites", "History Class"). Product cards stack the brand line, then the title, the price, and the availability |
| Voice | First-person and archival. "Readings" are essays on designers' histories (Undercover, Hysteric Glamour, Number (N)ine) |

**What to take:**

- The *principles*: monochrome restraint, square geometry, typography carrying the
  hierarchy, small uppercase tracked labels, portrait image rhythm, motion that stays
  out of the way, and plain archival section names.

**What not to take:**

- Its typefaces, its exact palette, or its storefront patterns (prices, cart, "Shop
  all"). Archive Ticker is a research instrument, not a shop.

## 2. Visual direction

> *A private research publication that reads like a market terminal.*

There are two registers:

- **Editorial:** large serif headlines, generous margins, and section folios. Used for
  the briefing lead, dossier titles, and entity profiles.
- **Terminal:** dense monospaced figures, hairline rules, and tight tables. Used for
  indices, scores, timestamps, and evidence.

Typography and rules create the hierarchy. Boxes, color, and shadows do not.

The name gives the product its signature element: a **ticker band**. It is a single hairline-ruled row under the masthead listing the strongest
real movers (`UNDERCOVER SCAB DENIM ▲ 12.4`). It shows only real scored data, it is
hidden when there is none, and it is static when the user prefers reduced motion.

## 3. Tokens

All tokens are CSS variables exposed through Tailwind's theme (planned file: `frontend/src/styles/tokens.css`).
**Light theme first.** Dark tokens are defined, but ship only if they are
straightforward (specification §10).

### Color

| Token | Light | Dark | Use |
|---|---|---|---|
| `--paper` | `#F3F1EC` (warm paper) | `#111110` | Page background |
| `--surface` | `#FFFFFF` | `#1A1A19` | Tables, panels |
| `--ink` | `#121212` | `#EDEBE6` | Primary text and strong rules |
| `--ink-muted` | `#5B5955` | `#A3A09A` | Secondary text and metadata |
| `--rule` | `#D8D4CC` | `#2E2D2A` | Hairline dividers |
| `--accent` | `#6E1A1A` (oxblood) | `#C46A5E` | The **single** accent: the lead trend, the active nav item, focus. Used sparingly |
| `--signal-up` / `--signal-down` | `--ink` / `--ink-muted` | same | Direction is carried by the **glyph and sign** (▲ +12.4 / ▼ −3.1). Color is never the only cue |
| `--state-stale` | `#735A14` | `#C9A54A` | Stale-data markers, always shown with the word "Stale". Contrast is 5.8:1 on paper |
| `--state-error` | `#9B2C2C` | `#E07B7B` | Errors, always with text |
| `--fixture` | `#3B3BB3` | `#8C8CF0` | The FIXTURE DATA stamp only |

The chart series palette (7 signal families) is finalized with the dataviz method when
charts are built (FE prototype task). It must be colorblind-safe and paired with
labels, never color alone.

### Typography (all SIL OFL, self-hosted via `next/font`)

| Role | Face | Size / line-height | Notes |
|---|---|---|---|
| Display | **Instrument Serif** 400 | 64/1.0 (lead), 48/1.05 (dossier) | Tracking −0.01em. Editorial register only |
| Heading | **Geist** 600 | 28/1.15, 20/1.25 | Section titles |
| Body | **Geist** 400 | 15/1.55, 13/1.5 (dense) | Interface and prose |
| Label | **Geist** 500, uppercase | 11/1.2, tracking 0.14em | Folios, column headers, filters, buttons |
| Figures | **Geist Mono** 400, tabular | 13/1.4, 20 (headline scores) | Every number, score, date, and timestamp |

The fonts were checked for licensing: Instrument Serif, Geist, and Geist Mono are all
under the SIL Open Font License. Two families and three weights keep the payload small.

### Space, grid, shape, motion

- **Spacing:** a 4px base. Scale: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96.
- **Grid:** 12 columns. Max width 1440px. Gutters 24px (desktop) and 16px (mobile).
  Margins 48 / 16.
- **Shape:** `border-radius: 0` everywhere. 1px `--rule` hairlines; 2px `--ink` rules
  for section breaks. **No shadows, gradients, or glass.**
- **Imagery:** 3:4 portrait frames, used only when the source and usage rights are
  known (specification §10.5). Otherwise there is a typographic treatment. Placeholders
  are visibly labelled.
- **Motion:** 150–250ms, `cubic-bezier(0.16,1,0.3,1)`. Press scale 0.98. Under
  `prefers-reduced-motion` everything except opacity is disabled, and the ticker
  stops.

## 4. Sitemap and navigation

```
Masthead:  ARCHIVE TICKER · folio (date · data as of <last successful collection>)
Ticker band (real movers only)
Primary nav:  BRIEFING   INDEX   CATALOG   DISCOVERIES   WATCHLISTS   SOURCES
```

| Route | Page | Register | HLD/API data |
|---|---|---|---|
| `/` | **Briefing:** the overview | Editorial + terminal | Trends (top accelerating / confident), discoveries count, alerts, source freshness |
| `/index` | **Index:** all trends | Terminal | `GET /trends` (ranked, filtered, paginated) |
| `/index/[entityId]` | **Dossier:** trend detail | Editorial + terminal | `GET /trends/{entity_id}`, `GET /entities/{id}/observations` |
| `/catalog` | **Catalog:** monitored entities, filterable by type. **Add entity** (W6) opens a form for name, type, aliases, and seed keywords | Terminal | `GET /entities`, `POST /entities` (with its initial keywords), `POST /entities/{id}/keywords` |
| `/catalog/[id]` | **Profile:** an entity or designer page. **Watch** (W3) adds it to a watchlist; **Pause monitoring** sets `monitoring = false` | Editorial | `GET /entities/{id}`, `PATCH /entities/{id}`, its trends, keywords, relations, candidates. The watch endpoint is agreed in Phase 0D |
| `/discoveries` | **Research inbox** (W4) | Terminal | `GET /discoveries`, `PATCH /discoveries/{id}` (approve and reject). **Edit, merge, and link to an existing entity need contracts agreed in Phase 0D**, because the HLD's PATCH covers only approve and reject |
| `/watchlists`, `/watchlists/[id]` | **Watchlists** | Terminal | Watchlists, items, and alerts (API in Phase 0D) |
| `/sources` | **Sources:** data health | Terminal | `GET /sources` |

The local MVP has no login and no settings beyond a minimal preferences page (D-007).

## 5. Wireframes (low fidelity)

**Briefing (`/`)**
```
ARCHIVE TICKER                                  MON 14 DEC 2026 · DATA AS OF 06:00 UTC
───────────────────────────────────────────────────────────────────────────────────────
UNDERCOVER SCAB DENIM ▲12.4 │ KAPITAL BORO ▲8.1 │ HELMUT LANG BONDAGE ▼3.0 │ …
───────────────────────────────────────────────────────────────────────────────────────
BRIEFING  INDEX  CATALOG  DISCOVERIES  WATCHLISTS  SOURCES
═══════════════════════════════════════════════════════════════════════════════════════
LEAD — ACCELERATING                     │ MOST ACCELERATED        VEL   CONF  7D
Undercover                              │ 01 Undercover Scab      82    High  ▲12.4
Scab Denim                              │ 02 Kapital Boro         74    Med   ▲8.1
(display serif, 64)                     │ 03 …
Search ▲ · Discussion ▲ · Listings —    │───────────────────────────────────────
2-line evidence-based summary.          │ HIGHEST CONFIDENCE · EMERGING
[ Read dossier → ]                      │ …
───────────────────────────────────────────────────────────────────────────────────────
NEW DISCOVERIES (4)   │ WATCHLIST ALERTS (2)   │ SOURCES  RSS ● 2h  ·  Trends ◐ stale 30h
```

**Index (`/index`)**: a filter bar (period, type, designer, signal, label, confidence)
over a dense sortable table. The columns follow specification §10.1: entity ·
designer · category · popularity · velocity · acceleration · confidence · label ·
7d · 30d · sources · updated. The numbers are set in mono.

**Dossier (`/index/[id]`)**
```
INDEX / DOSSIER                                                       [ Watch ]
Undercover Scab Denim                     POP 61  VEL 82  ACC +6  CONF HIGH  RISING
(display serif 48) · Undercover · Denim · Collection                 v1.0 · 06:00 UTC
───────────────────────────────────────────────────────────────────────────────────────
SUMMARY  (evidence-linked, 2–3 sentences)          │ METHOD · missing: resale (no source)
───────────────────────────────────────────────────────────────────────────────────────
SIGNALS — one small-multiple chart per signal family, shared time axis, gaps shown
 Search interest   ▁▂▃▅▆█  (relative index · Trends CSV)
 Discussion        ▁▁▂▄▅▇  (posts/day · RSS)
───────────────────────────────────────────────────────────────────────────────────────
EVIDENCE                                       │ RELATED
 14 DEC  Source · title · excerpt → link       │ Jun Takahashi (person) · Scab (collection)
```

**Profile (`/catalog/[id]`)** has an editorial header (name, type, aliases, relations),
then the entity's trends table, its keywords, attention over time, and pending
discoveries.

**Research inbox (`/discoveries`)** shows candidates as rows (text · type · related ·
evidence count · confidence · first seen). Selecting one opens a right-hand panel with
its evidence and the actions **Approve · Edit · Merge into… · Link to existing entity ·
Reject**, all reachable by keyboard. Edit, Merge, and Link need contracts from Phase 0D
(see §4).

**Watchlists** are lists of watched items, showing the latest change and the alerts
feed. **Sources** is a table of providers: approval status, health, last success, and
the last error.

## 6. Component inventory

| Component | States | Data it needs |
|---|---|---|
| Masthead + folio | normal, data-stale | `last_successful_collection_at` |
| Ticker band | populated, empty (hidden), reduced-motion (static) | top-N movers: name, velocity delta, label |
| Nav | active, focus | n/a |
| Score cluster (POP/VEL/ACC/CONF/label) | value, insufficient (`—` + reason), stale | 4 scores (nullable), confidence band, label, `score_version`, `calculated_at`, the score window |
| Trend table | loading (skeleton rows), empty (no data yet / no match), error, populated, stale rows | paginated trends with scores, deltas, sources, `updated_at` |
| Filter bar | default, active filters, invalid | facets: types, designers, signals, labels |
| Signal chart (one per family) | loading, populated, gaps, no-source, no-history, error | series: `measured_at`, value, unit, family, source, value_nature, quality_status |
| Evidence item | normal, excerpt-withheld (policy), link-unavailable | source, title, permitted excerpt, `published_at`, `collected_at`, URL, match confidence |
| Method note | complete, missing components | components included and missing, weights, version |
| Discovery row + panel | pending, needs_review, approved, rejected, merged; action in progress / failed | candidate fields (DATABASE.md `keyword_discoveries`), evidence (see data gaps) |
| Add-entity form (W6) | empty, validating, duplicate or alias match found, saved, error | name, type, aliases, seed keywords; a duplicate check against aliases |
| Source status | healthy, delayed, rate-limited, auth-required, failed, disabled, pending approval | approval_status, enabled, derived health, last run |
| Empty state | no data yet · no match · provider not configured · source failed | reason code |
| Freshness tag | fresh, stale (word + marker) | timestamp, expected cadence |
| FIXTURE DATA stamp | always visible on fixture-backed views | `__fixture` flag |

### Data gaps for Phase 0D

These are resolved in [API_CONTRACTS.md](API_CONTRACTS.md):

- `change_7d` and `change_30d`, and `confidence_band`: in ScoreSet and TrendRow.
- `calculated_at` as the updated time.
- The discovery actions edit, merge, and link: in `PATCH /discoveries/{id}`.

One item is still open: the discovery evidence link table (API-001, open question 2).

| Need | Current schema (DATABASE.md v2) | Interim rule, and what 0D must decide |
|---|---|---|
| All evidence behind a discovery | `keyword_discoveries` has one optional `source_record_id` and an `evidence_count` | Show the linked record plus "*n* more supporting records, not individually linked". **0D:** a discovery↔source-record link table |
| Trend `updated_at` | `trend_scores.calculated_at` | Use `calculated_at`. Freshness also shows the newest contributing `observations.collected_at` |
| 7-day and 30-day change | Score history (`trend_scores` rows over time) | The API derives them from stored history, never the browser. **0D:** defines the field names and NULL behavior |
| Confidence as Low, Med, or High | `confidence_score` is numeric | Bands come from configured thresholds and are returned by the API alongside the number. **0D:** the thresholds' home and the field shape |

## 7. Numeric display rules (all views: tables, charts, ticker, watchlists, dossier)

| Case | Source signal | Display |
|---|---|---|
| Measured zero | value 0 with a measured `quality_status` | `0`, like any number |
| Unknown, unavailable, or insufficient | NULL plus `quality_status` (or a NULL score with `insufficient_data`) | `—`, with the reason on hover or focus and in screen-reader text ("Insufficient data"). **Never 0.** |
| Stale | timestamp older than the source's expected cadence | The value, plus a **Stale** tag in `--state-stale` and the age ("30h") |
| No history yet | no observations for that series | Chart area shows "No observations collected yet", and no axis is drawn |
| Provider not configured or failed | source status | An empty state naming the reason (§6) |
| Load failed | API error | An inline error with a retry action. Values from earlier loads are not shown as current |
| Fixture | `__fixture` | The FIXTURE DATA stamp, whatever the value |

Chart series inputs carry `measured_at`, the value, the unit, the family, the source,
`value_nature`, and **`quality_status`**. A gap renders as a break in the line,
never as an interpolated or zero point.

## 8. Responsive behavior

- **Breakpoints:** 640 · 768 · 1024 · 1280.
- **Below 1024px:**
  - The briefing's two columns stack, with the lead first.
  - The nav collapses to a labelled menu button.
  - The ticker keeps one line and scrolls horizontally.
- **Below 768px:** the trend table becomes **ranked rows**: the entity, the
  VEL/CONF/label cluster, and the 7-day change. Tapping a row expands the rest. The
  table is not just shrunk.
- **Charts:** they stay full-width small multiples, keep their units and time axis, and
  reduce tick density.
- **Touch:** targets are at least 44px.

## 9. Accessibility

- WCAG 2.2 AA contrast. Every text token is at least 4.5:1 on its theme's `--paper`
  and `--surface`. The lowest is light `--state-stale` on paper at 5.8:1, and dark
  `--accent` on surface at 4.6:1.
- `--rule` hairlines are decorative (1.3:1). Input and control boundaries use `--ink`,
  for at least 3:1 (WCAG 1.4.11).
- Focus is visible: a 2px `--accent` outline.
- Tables are fully keyboard-navigable.
- Charts have text summaries and data-table fallbacks.
- Direction is never shown by color alone.
- The layout holds at 200% text zoom.

## 10. Fixture-data strategy (prototype before the API exists)

- Fixtures live only in `frontend/src/fixtures/` and are typed against the API
  contracts. Every fixture object carries `__fixture: true`.
- Any view rendering fixture data shows the **FIXTURE DATA** stamp.
- A lint or build check fails a production build if fixtures are imported outside
  development.
- Fixture values are obviously synthetic: round numbers, plus "Fixture" in the source
  names. They are never realistic-looking fake metrics.

## 11. Open design questions (owner)

| # | Question | Default if no answer |
|---|---|---|
| F1 | Visual direction | **Approved** (D-008). The owner notes the visuals "can be fixed later": function first |
| F2 | Light theme only for the MVP | **Approved** (D-008) |
