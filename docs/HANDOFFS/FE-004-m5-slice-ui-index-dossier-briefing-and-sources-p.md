# FE-004: M5 slice UI: Index, Dossier, Briefing and Sources pages on the live API

Task card: [docs/AGENT_QUEUE/FE-004.md](../AGENT_QUEUE/FE-004.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** M5 completes the first vertical slice. The owner opens the app and sees a real, explained trend: the ranked Index, a Dossier with scores, per-family charts, evidence and method notes, the Briefing and source health.
- **Background and relevant decisions:** ROADMAP M5. D-007 (local MVP), D-013 (drivers shown like news on a stock page), D-014 (14-vs-14 momentum, "what's moving now"). FRONTEND_DESIGN_SYSTEM §4–§9 and specification §10, §10.5, §24.2. Backend M4 (BE-009) and KB-1 (BE-010) are completed.
- **Scope (included):** the routes `/` (Briefing), `/index` (Index), `/index/[entityId]` (Dossier) and `/sources` (Sources); the masthead folio (data as of) and the ticker band; typed API reads; the loading, empty, error and stale states on every view.
- **Explicit exclusions:** discoveries, watchlists, alerts and preferences (later milestones); Watch actions; KB relationship panels beyond the `related` list already in the trend payload; any backend change (if a contract gap appears, it is raised on this card and not patched here).
- **Dependencies and prerequisites:** the backend running locally with migrations applied; the existing data (1,578 observations and 4 trend scores on 2026-12-16).
- **Relevant repository paths and documents:** `frontend/src/app/**`, `frontend/src/components/**`, `frontend/src/lib/api/**`; `docs/API_CONTRACTS.md` §4–§5; `docs/SCORING.md`; `docs/FRONTEND_DESIGN_SYSTEM.md`.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** read-only `GET /dashboard/overview`, `/reports/moving-now`, `/trends`, `/trends/{id}`, `/trends/{id}/evidence`, `/entities/{id}/observations` and `/sources`, through the generated `openapi-fetch` schema (`npm run gen:api`).
- **Database implications and migrations:** none.
- **Data/provider permissions (if relevant):** evidence excerpts are shown only when the API returns them (expired or withheld excerpts are already filtered server-side). No direct provider calls.
- **Error, missing-data, and failure behavior:** follows design-system §6 and §7. NULL and insufficient values render as `—` with the reason, never 0. Stale values carry a Stale tag with their age. Gaps break the chart line. A failed or unconfigured source shows a named empty state and the app keeps working. An API failure shows an inline error with retry.
- **Security, privacy, compliance requirements:** the backend is called server-side only (existing client); no new env vars or secrets; external evidence links use `rel="noopener noreferrer"`.
- **Acceptance criteria (each one verifiable):**
  1. `/index` lists trend rows from `GET /trends` with the §10.1 columns. Sorting and filtering (type, label, confidence, signal) are URL-driven and survive reload.
  2. `/index/[entityId]` shows the score cluster, the explanation summary, the method note with missing components named, one chart per signal family from real observations (gaps as breaks), evidence (drivers) and related entities.
  3. `/` shows the lead, most accelerated, the "what's moving now" groups and source freshness. Non-slice fields are hidden, not faked.
  4. `/sources` shows every source with approval status, derived health, last success and the last error.
  5. With the backend stopped, or a source in `failed` health, the pages render named error or empty states without crashing (verified in e2e by route interception).
  6. The numeric rules hold: null never renders as 0; stale shows its age; measured zero shows `0`.
  7. Keyboard navigation reaches the table sort controls, filters and links; reduced motion stops the ticker.
- **Required tests and exact expected verification:** `npm run typecheck`, `npm run lint`, `npm test` (unit: the formatting and null rules, sorting/filter param handling, chart gap segmentation, state components) and `npm run e2e` (one spec per page against the live API, plus the failure scenarios) all pass; `npm run build` succeeds; then a manual walkthrough on the dev server.
- **Commands the owner is expected to run:** none for review; the owner walkthrough uses `docs` run instructions.
- **Branch/worktree expectations:** `claude/FE-004-slice-ui`, stacked on `codex/BE-010-kb-store`.
- **Approval gates and open questions for the user:** none for the plan. Adding the `recharts` dependency follows the CLAUDE.md stack. The merge into `main` is batched as a release escalation.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:** see §1; the four slice pages on the live API with full state handling.
- **Ambiguities / conflicts found:** the route `/index` names the page "Index" while Next treats `index` as an ordinary segment, which works. The Briefing's discoveries and alerts tiles are omitted until their phases (API §5 returns `null`/`[]`). Period selection on the Dossier uses `period=7d|30d|90d`.
- **Git state observed (branch, `git status` summary):** new branch `claude/FE-004-slice-ui` from `a6a26c2` (BE-010 completed); clean tree.
- **Plan (files, steps, tests, risks):**
  1. `npm i recharts`; regenerate `schema.d.ts` with `gen:api` against the running backend.
  2. `src/lib/api/reads.ts`: typed server-side fetchers that return `{data}` or a typed error state. `src/lib/format.ts`: the numeric rules (null reason → `—`, stale age, signed deltas, mono formatting).
  3. Components: `ScoreCluster`, `TrendTable` (sortable header links), `FilterBar` (GET form), `FreshnessTag`, `SignalChart` (client, Recharts; nulls split into segments, never interpolated), `EvidenceList`, `MethodNote`, `SourceTable`, `TickerBand` (reduced-motion static), plus the existing `States`.
  4. Pages: `app/page.tsx` (Briefing), `app/index/page.tsx`, `app/index/[entityId]/page.tsx`, `app/sources/page.tsx`; each dynamic read sits under `Suspense` with a skeleton (the FE-003 Cache Components lesson); `not-found` for unknown entities; the masthead folio uses `data_as_of`.
  5. Tests: vitest for format, the filter/sort params, chart segmentation and the components' states; Playwright specs per page against the live API, plus route-interception cases for a 500 response and a failed source.
  6. Docs: update FRONTEND_DESIGN_SYSTEM (implemented status), ROADMAP M5 and the run instructions; bump `Last reviewed`.
  - **Risks:** only 4 scores exist, so the Index is short (tests assert structure, not counts); Recharts must stay client-only; performance of per-family series on long histories (bounded by `period`).

## 3. Plan decision (written by requester or user)

- **User, 2026-12-16 (recorded by claude):** approved. Asked "Do you approve the M5 plan, and do you want the merge to main after M5 or now?", the owner answered "yes". The plan is approved as written; the merge into `main` is batched after M5 and needs the owner's confirmation at release time.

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

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
