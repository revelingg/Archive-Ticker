# Frontend design system

> **Status:** v1, approved by the owner (D-008); the visual polish can change later · Last reviewed: 2026-12-17 (FE-007).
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
real movers (`UNDERCOVER SCAB DENIM ▲+12.4%`; falls read `▼−3.0%`). It shows only real scored data, it is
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
Primary nav:  BOARD   INDEX   CATALOG   DISCOVERIES   WATCHLISTS
```

The app answers two questions: **what is trending now, and why** (D-016). Provider names,
API names, raw metric names and source health are never shown to users; they stay in the
API, the database and these docs.

| Route | Page | Register | HLD/API data |
|---|---|---|---|
| `/` | **Board:** biggest movers, the "what's moving now" groups when non-empty, and every tracked item ranked | Editorial + terminal | `GET /trends`, `GET /reports/moving-now` |
| `/index` | **Index:** the board with filters (type, trend, confidence) and sortable momentum and confidence | Terminal | `GET /trends` (ranked, filtered, paginated) |
| `/index/[entityId]` | **Detail:** reached by clicking a name. The 2-week change, trend, momentum and confidence; a plain-language "Why it's trending" summary; search history; related | Editorial + terminal | `GET /trends/{entity_id}`, `GET /entities/{id}/observations` (full history), `GET /trends/{entity_id}/evidence` (hashtag themes only) |
| `/catalog` | **Catalog:** monitored entities, filterable by type. **Add entity** (W6) opens a form for name, type, aliases, and seed keywords | Terminal | `GET /entities`, `POST /entities` (with its initial keywords), `POST /entities/{id}/keywords` |
| `/catalog/[id]` | **Profile:** an entity or designer page. **Watch** (W3) adds it to a watchlist; **Pause monitoring** sets `monitoring = false` | Editorial | `GET /entities/{id}`, `PATCH /entities/{id}`, its trends, keywords, relations, candidates. The watch endpoint is agreed in Phase 0D |
| `/discoveries` | **Research inbox** (W4) | Terminal | `GET /discoveries`, `PATCH /discoveries/{id}` (approve and reject). **Edit, merge, and link to an existing entity need contracts agreed in Phase 0D**, because the HLD's PATCH covers only approve and reject |
| `/watchlists`, `/watchlists/[id]` | **Watchlists** | Terminal | Watchlists, items, and alerts (API in Phase 0D) |

The local MVP has no login and no settings beyond a minimal preferences page (D-007).

## 5. Wireframes (low fidelity)

**Board (`/`)**
```
ARCHIVE TICKER                                                    DATA AS OF 15 DEC, 09:24 UTC
DIOR JEANS ▲+17.4%  │ …                                  (ticker: green up, red down)
BOARD  INDEX  CATALOG  DISCOVERIES  WATCHLISTS
═══════════════════════════════════════════════════════════════════════════════════════
What's trending (display serif)
BIGGEST MOVERS   [ Dior Jeans  ▲+17.4%  Holding steady ]  [ … ]  [ … ]
ALL TRACKED (n)                                                     Filter and sort →
 #  NAME (link)        TREND            2-WEEK CHANGE  MOMENTUM   CONFIDENCE    UPDATED
 1  Dior Jeans · Dior  Holding steady   ▲+17.4%         54 ▬▬▬     Early signal  ◐ Data 39h old
 2  Saint Laurent      Not enough data  —              —          —             —
```

**Index (`/index`)**: the same board, with a filter bar (type, trend, confidence) and
sortable Momentum and Confidence headers. Filters and sort live in the URL.

**Detail (`/index/[id]`)**
```
BOARD / DETAIL
Dior Jeans (display serif) · Garment · Dior
2-WEEK CHANGE ▲+17.4%   TREND Holding steady   MOMENTUM 54 ▬▬   CONFIDENCE Early signal   ◐ Data 39h old
───────────────────────────────────────────────────────────────────────────────────────
WHY IT'S TRENDING   plain-language paragraphs built only from collected data: the search
                    change, the seasonal context, the latest scan's post and video counts,
                    recurring hashtags, what isn't counted yet, and how much to trust it
SEARCH HISTORY      Google Trends index, area chart, range 2W · 1M · 3M · 1Y · All (each picks its covering series), gaps break the line
RELATED             Dior (Designer)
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
feed.

## 6. Component inventory

| Component | States | Data it needs |
|---|---|---|
| Masthead + folio | normal, data-stale | `last_successful_collection_at` |
| Ticker band | populated, empty (hidden), reduced-motion (static) | scored items with a 2-week change, coloured up/down |
| Nav | active, focus | n/a |
| Detail header (change · trend · momentum · confidence) | value, insufficient (`—` + reason), stale | ScoreSet (API §4), in plain words: labels and confidence bands are worded ("Holding steady", "Early signal") |
| Board | loading (skeleton rows), empty (no data yet / no match), error, populated, stale rows | TrendRow: entity, scores, freshness. No provider columns |
| Filter bar | default, active filters, invalid | facets: types, trend labels, confidence |
| Search chart | populated, gaps, no-history, error; range 2W/1M/3M/1Y/All. Each range draws the most recent series that spans it (else the longest), so short ranges use daily data and long ones the weekly history. Series are never merged, and a note says levels aren't comparable across ranges | the search series with the most recent real values (Google rescales each request), plotted on `display_index`: a 0–100 mean across the seed's searched names (BE-011), on a hard 0–100 axis. Raw alias sums are never mixed in, and points without it are gaps. **Exception:** a series with no `display_index` at all keeps its raw values on an automatic axis, captioned as a sum that can exceed 100. Real values are never clipped |
| "Why it's trending" summary | scored, not enough data, nothing collected | the current ScoreSet, observations and post texts (hashtags only). Never invents a direction |
| Discovery row + panel | pending, needs_review, approved, rejected, merged; action in progress / failed | `GET /discoveries/{id}`. Actions via `PATCH` `action` (API §5) |
| Add-entity form (W6) | empty, validating, duplicate or alias match found, saved, error | name, type, aliases, seed keywords; a duplicate check against aliases |
| Empty state | no data yet · no match | reason code. Provider failures surface as "not enough data" or stale data, never as provider names |
| Freshness tag | fresh, stale (word + marker) | timestamp, expected cadence |
| FIXTURE DATA stamp | always visible on fixture-backed views | `__fixture` flag |

### Data sources for these components (resolved in [API_CONTRACTS.md](API_CONTRACTS.md))

| Need | Comes from |
|---|---|
| A trend's "updated" time | ScoreSet `calculated_at`, chosen by the score selection rules (API §4) |
| 7-day and 30-day change | `change_7d` and `change_30d`, server-derived from comparable scores (API §4) |
| Confidence High, Med, or Low | `confidence_band` (thresholds are set in Phase 4) |
| Discovery evidence | `GET /discoveries/{id}` `evidence`: every visible linked record |
| Reject reason or review note | `review_note` |
| Seed / manual / discovered label | EntitySummary `origin` |

**How each empty-state reason is derived:**

| Reason | Derived from |
|---|---|
| No data yet | No current score, or a series with no points |
| No match | An empty page while filters are active |

## 7. Numeric display rules (all views: tables, charts, ticker, watchlists, dossier)

| Case | Source signal | Display |
|---|---|---|
| Measured zero | value 0 with a measured `quality_status` | `0`, like any number |
| Unknown, unavailable, or insufficient | NULL plus `quality_status` (or a NULL score with `insufficient_data`) | `—`, with the reason on hover or focus and in screen-reader text ("Insufficient data"). **Never 0.** |
| Stale | timestamp older than the source's expected cadence | The value, plus "◐ Data 30h old" in `--state-stale` (word, marker and age). Fresh data reads "Updated 2h ago" |
| No history yet | zero real (non-null) search readings; or readings exist but no single search has two | "No search history collected yet." is reserved for zero readings. Otherwise: "Not enough comparable search readings yet: the chart needs at least two from the same search." Separate searches (geographies) are never merged. No axis is drawn; the summary may still date the readings |
| Provider not configured or failed | source status | Never shown as a provider status (D-016). Affected items read "Not enough data yet" or show their stale data age |
| Load failed | API error | An inline error with a retry back to the same view (filters, sort, page). Each read fails on its own: a failed report, observations or posts read keeps the rest of the page, and the summary makes no claim about data it could not load. A board read that fails on any page fails as a whole rather than ranking a partial list |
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
