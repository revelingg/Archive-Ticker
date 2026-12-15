# FE-002: M2 frontend shell and catalog UI

Task card: [docs/AGENT_QUEUE/FE-002.md](../AGENT_QUEUE/FE-002.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** Milestone **M2** (ROADMAP; approved in D-009;
  user: "start M2"). A browser UI to browse and add catalog entities against the real
  M1 API. It favors function over polish (D-008).
- **Background and relevant decisions:** API_CONTRACTS v1; FRONTEND_DESIGN_SYSTEM
  (tokens, the states in §6 and §7); D-008 (no login).
- **Scope (included):** `frontend/`:
  - Next.js 16 with design tokens, fonts, the masthead and nav;
  - generated OpenAPI types and a server-only typed client;
  - the Catalog page (search and type filters, keyset pagination, Add entity form);
  - the Profile page (aliases, keywords, monitoring toggle, relationships, scores
    placeholder);
  - loading, empty, error, and not-found states;
  - Vitest unit and component tests, and Playwright e2e.

  Doc updates: the root README, `frontend/README.md`, ARCHITECTURE (the frontend row),
  `.env.example` (`API_BASE_URL`), and ROADMAP.
- **Explicit exclusions:** Briefing, Index, Dossier, and Sources (M5); charts; visual
  polish.
- **Acceptance criteria.** *Codex judges these as API-integration reviewer:*
  1. The frontend uses only API v1 shapes and status codes, through generated types.
     No hand-written API types, and no browser-to-backend calls.
  2. The error envelope is mapped correctly. A 409 shows the match with a link; 422,
     400, and 404 are handled; an unreachable backend shows a clear message.
  3. Keyset pagination passes the cursor and filters back unchanged.
  4. Writes go through server actions that revalidate the affected pages.
  5. The M2 roadmap acceptance (create, add a keyword to the seeded Undercover,
     re-create → 409) is evidenced by the e2e results below.
  6. `check_docs.py` passes.
- **Branch/worktree expectations:** `claude/FE-002-frontend-shell`. Codex does not
  commit. **Network:** `npm run build` downloads Google fonts and e2e needs a running
  stack. Codex can run `npx tsc --noEmit`, `npx eslint`, and `npm test` offline.
- **Approval gates and open questions for the user:** None.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: milestone M2 as specified in ROADMAP.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Built the M2 UI per scope. Key design decisions:
  - Server components plus server actions mean the browser never calls the backend,
    so there is no CORS.
  - Every uncached read is wrapped in `<Suspense>`, as Cache Components requires.
    The Next 16 bundled docs were read first, per `frontend/AGENTS.md`.
  - `@types/node` was bumped from ^20 to ^26, to match the Node 26 runtime and
    vitest 5's peer requirement.
- **Commands actually run and their results** (Claude, 2026-12-14):
  - `npx tsc --noEmit`: ok. `npx eslint`: ok (no output).
  - `npm test` (vitest 5.1.2): **3 files, 5 tests passed**.
  - `npm run build` (Next 16.5.1): compiled. `/catalog` and `/catalog/[id]` are
    partial prerenders (◐).
  - `next start` plus curl smoke test: `/` returns 307 to `/catalog`; search finds
    Undercover; the profile renders its controls and empty states; the unknown-id page
    is the 404; the no-match empty state and the pagination link both render.
  - `npx playwright test` (Chromium) against the live stack: **3 passed**: create an
    entity with alias and keyword; re-create Undercover gives the conflict alert, and
    "View existing" opens it; add a keyword to the seeded Undercover. The test rows
    were deleted afterwards (31 entities, 0 keywords).
  - `npm install`: **0 vulnerabilities**.
- **Notes for the reviewer:** the backend OpenAPI marks `latest_scores` and
  `freshness` as **optional** on Item and Detail, and `language` (KeywordInput) and
  `monitoring` (Create) as **required**. API v1 says responses always include fields,
  and `language` defaults to `en`. The frontend tolerates both. Is this a backend
  schema fix for a later BE task?
- **Docs updated:** README, `frontend/README.md`, ARCHITECTURE, ROADMAP, and
  `.env.example`. `check_docs.py`: ok (23 files).

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
