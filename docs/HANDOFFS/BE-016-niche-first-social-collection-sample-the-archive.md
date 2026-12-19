# BE-016: Niche-first social collection: sample the archive-fashion niche per platform and recognise designers and items (D-019)

Task card: [docs/AGENT_QUEUE/BE-016.md](../AGENT_QUEUE/BE-016.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome (D-019):**
  - Social collection watches the **archive-fashion niche as a whole**, not per seed.
  - Each cycle, it samples the niche on Instagram and TikTok through the existing approved Apify social providers, then **recognises** which seeded designers, people, items and seasons the posts discuss, using the catalog and KB terms (English and Japanese aliases, product codes, tenures).
  - It produces, per entity and window, a **niche share**: the distinct posts mentioning the entity divided by the comparable sample size. The scoring card (next) consumes this.
- **Design (DISCOVERY §8 and the owner's prototype notes):**
  1. **Niche queries:** a configured, owner-tunable set, defaulting to `#archivefashion` plus a small list of archive or vintage designer niche tags. Never broaden to general fashion or brand-only searches to fill a quota; report shortfalls instead.
  2. **Two samples, kept apart:**
     - a **comparable** recent sample, newest first, per platform per window: target 500, provisional floor 300;
     - a **popular** sample of about 100 for leads only.
     - Only the comparable sample is used for shares.
  3. **Deduplicate** by platform post ID. Treat obvious reposts with new IDs as the same evidence where they can be detected; otherwise record it as a known limit.
  4. **Recognition:**
     - Lexical first: word-boundary, case- and accent-insensitive matching of catalog names, aliases, `known_as` terms (including Japanese script) and product codes in the caption and hashtags.
     - Creator × brand mentions are attributed with **tenure dates** (so Kris Van Assche's era is never credited to Slimane).
     - Record the matched entity IDs and the claim or alias reference; keep the caption text transient, under the existing excerpt and retention rules (DATA_POLICY). Never store authors.
     - Vector retrieval (the local E5 model) is a separate later card; leave a hook.
  5. **Output:** one observation per entity, platform and window:
     - `signal_family=social_discussion`, `metric_name=niche_share`, `value_nature=sampled`;
     - quality is `partial` when the sample is below the floor or coverage of the window isn't shown;
     - plus the counts (mentions, sample size) in metadata.
     - The niche total is stored too, so the share can be recomputed.
  6. **Budget and cadence:**
     - Weekly by default.
     - Estimate the per-cycle cost (about 600 posts per platform; about $3.8 a week at the 2026-12-15 prices) and stop at the Apify guard.
     - No launch on page load; no live runs in this task (fixtures only).
- **Exclusions:**
  - scoring changes (next card);
  - the investigation trigger (lead generation; later);
  - marketplace collection;
  - vector retrieval;
  - frontend changes.
- **Acceptance:**
  1. A cycle samples only the configured niche queries per platform, and keeps the comparable and popular samples separate.
  2. Deduplication works by post ID.
  3. Recognition matches English and Japanese aliases and product codes, and respects tenure dates; there are negative controls (general words, other brands).
  4. Shares are computed from the comparable sample only, with counts in metadata; below the floor gives `partial`.
  5. No author storage; captions are transient or retention-bound.
  6. The budget stop works.
  7. pytest (including PostgreSQL) and `alembic check` pass.
  8. DISCOVERY §8 (this moves it from experimental to implemented, apart from scoring), DATA_POLICY, DATABASE and ARCHITECTURE §11 are updated.
- **Approval gates:** live runs wait for the owner's Apify Starter plan and `APIFY_MONTHLY_BUDGET_USD`.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome** — Build a weekly, fixture-tested Instagram and TikTok niche cycle. Derive traceable entity shares from distinct comparable posts and isolate popular leads. Leave scoring, triggers, vectors, marketplace and UI unchanged.
- **Ambiguities / conflicts found** — The TikTok note excludes paid sorting, date and popularity filters. Please confirm that unsupported sample modes should report a shortfall. Local timestamp ordering cannot prove upstream coverage. No paid options or live calls. Confirm proposed configurable defaults of #archivefashion, #archivedesigner and #designervintage.
- **Git state observed** — Clean on `codex/BE-016-niche-collector`.
- **Plan**
  1. Add niche settings and a separate weekly ingestion entry point. Reuse providers/social.py and providers/apify.py for approved Actors, estimate the full cycle and enforce the monthly guard before each launch. Keep live collection gated. Split platform targets of 500 recent and 100 popular across configured tags without fallback searches.
  2. Partition by platform, window and sample mode. Filter by post time, sort recent posts newest first, deduplicate across tags by platform ID and explicit repost origin, and document undetectable copies. Track coverage, truncation and shortfalls independently.
  3. Load scoped catalog and KB terms through repositories. Add a replaceable lexical matcher for captions and hashtags with Unicode boundaries, Japanese aliases, case/accent folding and exact codes. Require dated evidence for tenure attribution. Keep only permitted post references and matched entity and alias or claim IDs. Discard text and authors.
  4. Persist the distinct comparable total once per scoped platform window and link append-only social_discussion niche_share observations to it. Count each entity once per post, include both counts and sampled nature, mark below 300 or unproven coverage partial and use NULL for an empty denominator. Verify replay and isolation constraints, adding an Alembic migration if needed.
  5. Test with labelled fixtures and PostgreSQL, including sample separation, duplicates, boundary and tenure negatives, privacy, missing coverage, budget stops and replay. Update DISCOVERY §8, DATA_POLICY, DATABASE and ARCHITECTURE §11. Run Ruff lint and format checks, type checking, pytest, migration checks including alembic check, docs and sanitization.

## 3. Plan decision (written by requester or user)

- **Claude (requester), 2026-12-19: approved.**
  1. **Unsupported sample modes report a shortfall:** yes. Never substitute a paid sort, date or popularity filter, and never broaden queries. A shortfall is data the owner needs to see.
  2. **Coverage:** agreed, local timestamp ordering doesn't prove upstream coverage. Mark the comparable sample `partial` unless coverage is shown.
  3. **Default niche tags:** `#archivefashion`, `#archivedesigner`, `#designervintage`. They're owner-tunable through settings; document where they're set.
  4. **NULL for an empty denominator,** never 0. Confirmed.

## 4. Completion report (written by owner)

- **Summary:**
- **Files created / modified / deleted:**
- **Diff (or how to view it):**
- **Commands actually run and their results:**
- **Tests not run and why:**
- **Mocked / incomplete / unverified behavior:**
- **Deviations from the approved plan:**
- **Follow-up work:**
- **Docs updated (or 'none needed: <reason>'), and `scripts/check_docs.py` result:**
- **`scripts/sanitize.py --all` result, and any `sanitize: allow` markers added (with reasons):**

## 5. Review (written by reviewer: claude)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
