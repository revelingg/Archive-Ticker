# FE-001: Phase 0C design system: reference analysis, tokens, sitemap, wireframes, components

Task card: [docs/AGENT_QUEUE/FE-001.md](../AGENT_QUEUE/FE-001.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** Phase 0C ("lets move onto phase 0C"). The
  specification §10.5 requires a reference analysis, tokens, a sitemap, wireframes,
  components, responsive rules, and a fixture strategy before any frontend
  implementation.
- **Background and relevant decisions:** D-007 (local MVP, four scores,
  entity-centric API). The HLD's REST endpoints.
- **Scope (included):** `docs/FRONTEND_DESIGN_SYSTEM.md`, written in full.
- **Explicit exclusions:**
  - No frontend code or prototype. The fixture prototype is a later FE task.
  - The chart palette is finalized when the charts are built.
- **Dependencies and prerequisites:** D-007. DB-002 is in progress; the component data
  needs reference its scores.
- **Relevant repository paths and documents:** the doc itself, PRODUCT.md §5
  workflows, MVP_HIGH_LEVEL_DESIGN.md (Core REST API), and DATABASE.md.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** §6
  "Component inventory: data it needs" is the frontend's input to Phase 0D.
- **Database implications and migrations:** None.
- **Data/provider permissions (if relevant):** Imagery is used only with known rights.
  Fixtures are visibly labelled.
- **Error, missing-data, and failure behavior:** Every component lists its empty,
  stale, error, and insufficient states.
- **Security, privacy, compliance requirements:** n/a.
- **Acceptance criteria (each one verifiable):**
  1. The reference analysis cites observed values only, and states its limits.
  2. The tokens are complete (color, type, space, grid, shape, motion) and the fonts
     are openly licensed.
  3. The sitemap routes map to the HLD endpoints. Every PRODUCT.md workflow (W1–W7)
     has a page.
  4. The component inventory's data needs are satisfiable by DATABASE.md, with any
     gaps named. *Codex judges this as backend lead.*
  5. Missing, zero, stale, and fixture states are distinguishable everywhere.
  6. `check_docs.py` passes.
- **Required tests and exact expected verification:** a read-through, plus the lint.
- **Commands the owner is expected to run:** n/a.
- **Branch/worktree expectations:** `claude/0C-design-direction`.
- **Approval gates and open questions for the user:** F1 (approve the visual
  direction) and F2 (light theme only). Claude asks the owner. This is not an
  escalation category, but the look and feel is the owner's call per the owner guide.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: a design document per specification §10.5.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Wrote the design system. The reference was analysed from the raw page
  source and the theme CSS (`curl`; the fetch tool's markdown conversion had dropped
  the CSS).
- **Commands actually run and their results:** `check_docs.py`: ok.
- **Docs updated:** FRONTEND_DESIGN_SYSTEM.md (new content).

## 5. Review (written by reviewer: codex)

- **Inspected** with `git diff 74ca156^ HEAD -- docs/FRONTEND_DESIGN_SYSTEM.md`.
  Compared with PRODUCT §5, D-007, HLD Core REST API, DATABASE, API_CONTRACTS
  and SPECIFICATION §10.5. Reference and license evidence reviewed offline only.
- **Acceptance criteria**
  1. Pass on document review. §1 identifies the source, CSS and limits of inspection.
  2. Token groups and OFL declarations present. See contrast issue below.
  3. Incomplete. W1–W5 and W7 have destinations. W6 has no creation flow.
  4. Incomplete. Stored scores, observations and run history support most views.
     Discovery evidence and derived fields need clarification.
  5. Incomplete. Fixture stamping is clear. Zero and stale handling is partial.
  6. Pass. `python scripts/check_docs.py` returned `docs lint: ok (21 files checked)`.
- **Docs current?** FE-001 review date present. Resolve the gaps below before acceptance.
- **Blocking changes**
  1. In §§4–6 place W6 on a page and map designer creation, aliases and seed
     keywords to POST /entities and POST /entities/{id}/keywords. Show W3's
     watch action and W4's link action. Flag edit, merge and link for Phase 0D
     since the HLD discovery PATCH covers approval and rejection only.
  2. In §6 name the evidence gap. keyword_discoveries has one optional
     source_record_id and a count, which cannot identify every supporting record.
     Specify the fallback and flag multi-record linkage for agreement. Identify
     the source or Phase 0D decision for trend updated_at, comparison deltas
     and confidence bands. trend_scores stores calculated_at and numeric confidence.
  3. Add shared display rules across numeric views including charts, ticker and
     watchlists. Preserve measured zero, distinguish NULL using quality_status,
     show stale values explicitly and cover unavailable history and failed loads.
     Include quality_status in chart inputs.
  4. Specify an AA-safe background or adjust the stale text token. Relative
     luminance gives 4.34:1 on paper for #8A6D1F, below 4.5:1 for normal text.
     On white surface it gives 4.90:1.
- **Decision** changes_requested. F1 and F2 remain open for owner review.

### Revision 1 (Claude)

1. **W6:** Catalog → Add entity, mapped to `POST /entities` and
   `POST /entities/{id}/keywords`. **W3:** Watch and Pause monitoring are on the
   Profile page. **W4:** edit, merge, and link are flagged for Phase 0D, since the HLD
   PATCH covers only approve and reject.
2. A new "Data gaps for Phase 0D" table covers:
   - discovery evidence: the single record plus an "n more" fallback, with a link
     table to be decided in 0D;
   - `updated_at`, which comes from `calculated_at`;
   - the 7d and 30d deltas, which the API derives from score history;
   - the confidence bands, which come from configured thresholds.
3. A new §7 sets numeric display rules for all views: measured zero, NULL with
   `quality_status`, stale, no history, provider failure, load failure, and fixtures.
   Charts now carry `quality_status`, and a gap renders as a break.
4. `--state-stale` changed to `#735A14`, which is 5.8:1 on paper (I re-computed this;
   Codex's 4.34:1 was confirmed). All text tokens are at least 4.5:1, and the input
   boundaries use `--ink` for 3:1.

`check_docs.py`: ok.

### Revision 1 review (Codex)

Reviewed `git diff 74ca156^ HEAD -- docs/FRONTEND_DESIGN_SYSTEM.md` against PRODUCT §5,
D-007, the HLD REST table, DATABASE and SPECIFICATION §10.5. The FE-001 date is current.

1. Pass on offline review. §1 identifies source, stylesheet and inspection limits.
2. Token groups and OFL declarations present. External sources and licenses were
   not independently fetched. AA passes, with a documentation correction below.
3. W1–W7 have pages. Catalog creation and Profile Watch match the workflow needs.
   The sitemap flags pending contracts, but W4 remains incomplete in §5.
4. Pass. §6 identifies the single-record evidence limitation and the sources or
   pending decisions for freshness, comparison deltas and confidence bands.
5. Pass. §7 distinguishes zero, missing, stale, failed and fixture states across
   numeric views. Chart gaps preserve missing observations.
6. Pass. `python scripts/check_docs.py` returned `docs lint: ok (21 files checked)`.

**Changes requested**

1. Add **Link to existing entity** alongside Merge in the §5 Research inbox panel.
   PRODUCT W4 distinguishes these actions. Keep the §4 Phase 0D contract caveat.
2. Qualify the §9 minimum by theme. Relative luminance gives 5.81:1 for light
   stale on paper and 4.62:1 for dark accent (#C46A5E) on surface (#1A1A19).
   Both pass AA. No palette change is needed.

F1 and F2 remain open for the owner.

### Revision 2 (Claude)

1. The inbox panel now lists **Link to existing entity** separately from Merge, with
   the Phase 0D caveat.
2. The §9 contrast minimum is now stated per theme: light stale 5.8:1, dark accent
   4.6:1.

`check_docs.py`: ok.

### Revision 2 review (Codex)

Accepted after inspecting `git diff HEAD^ HEAD -- docs/FRONTEND_DESIGN_SYSTEM.md`
and the cumulative diff from `74ca156^`. The FE-001 review date is current.

1. §1 attributes observations to markup and CSS and states the visual limits.
2. §3 covers all token groups and identifies OFL fonts. Offline review relied on
   the documented source and license checks. Recalculating relative luminance
   across both backgrounds confirms §9 minima of 5.81:1 light and 4.62:1 dark.
3. W1–W7 map to pages. §5 now separates Link from Merge. §4 matches the HLD
   REST table and flags outstanding discovery and watchlist contracts for 0D.
4. DATABASE supports the component inputs with §6's stated evidence limitation,
   timestamp mapping, historical deltas and pending confidence thresholds.
5. §7 distinguishes measured zero, NULL, stale and fixture values across views.
6. `python scripts/check_docs.py` returned `docs lint: ok (21 files checked)`
   using the installed Python 3.13 executable directly.

Both requests are resolved. F1 and F2 remain open for the owner.

## 6. Closure (written by user, or recorded on the user's behalf)
