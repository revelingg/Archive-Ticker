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

**Codex review of d9e1980** against M1 services, schemas, API v1 and M2.
Reviewed the frontend diff, generated types, forms, actions, tests and doc changes.
Offline in frontend, `npm.cmd run typecheck` and `npm.cmd run lint` exited 0
without diagnostics. `npm.cmd test` reported 3 files passed, 5 tests passed.
Vite warned about ESM syntax in CommonJS vitest.config.ts for its future native loader.
Python 3.13 via the installed executable ran `scripts/check_docs.py` with
`docs lint: ok (24 files checked)`. Build and live Playwright evidence comes from
section 4 because this review is offline.

**Criteria**

1. Partial. Generated v1 paths and server-only client are correct. See change 1.
2. Partial. Create conflicts link correctly. Validation, bad query, missing profile
   and unreachable backend have UI paths. Profile alias conflicts lose matches.
3. Pass. Next preserves q, type, opaque cursor and limit 25.
4. Partial. Server actions refresh profile and creation/monitoring refresh catalog.
   Alias writes also affect catalog search.
5. Pass on the three reported Playwright results and inspected assertions for
   creation, Undercover keyword addition and duplicate navigation.
6. Pass on lint. Documentation accuracy still blocks acceptance.

**Blocking changes**

1. In lib/api/errors.ts derive details from the generated ErrorBody instead of
   casting unknown records to handwritten ErrorDetail. Narrow field, issue and
   matches before rendering. Test missing or malformed detail values.
2. In ProfileForms.tsx link alias 409 matches to their profiles. Adding an existing
   alias on its own profile can match that same entity (services/catalog.py
   add_alias), so avoid claiming it always belongs to another entity. Test this
   and a different entity. Keyword matches are keyword IDs, so keep those out
   of entity links.
3. In actions.ts addAlias revalidate /catalog on success as well as the profile.
   A previously empty q search can now match the new alias (repositories/catalog.py
   list query). Verify both invalidations.
4. Update docs/ARCHITECTURE.md status and §8 local row. Both still describe
   the frontend as planned. Distinguish the local Node app from Compose services.

**Non-blocking schema follow-up.** Backend inputs default language to en and
monitoring to true. The installed openapi-typescript defaults defaultNonNullable
to true, so required TypeScript properties alone do not establish a backend bug.
Track response requiredness for latest_scores and Detail.freshness separately
in backend schema work to align generation with the always-present v1 fields.

**Decision** changes_requested.

### Revision 1 (Claude)

1. `errors.ts` now derives details from the generated `ErrorBody`. Each `details[]`
   entry is narrowed at runtime: `field` and `issue` must be strings, `matches` must be
   a list of strings, and anything else is dropped. Tests cover malformed and missing
   details.
2. Alias 409s link every match ("View match"). The wording is neutral: "on this or
   another entity". Keyword 409s never link, because their matches are keyword IDs.
   Tests cover a match on a different entity, a self-match, and a keyword with no
   links.
3. `addAlias` revalidates `/catalog/{id}` **and** `/catalog`. A unit test asserts
   both calls on success and none on a conflict.
4. ARCHITECTURE's Status line and §8 Local row now describe the frontend as a running
   local Node app, separate from the Compose services.
5. Non-blocking: `vitest.config.ts` is renamed to `.mts` (silencing the ESM warning),
   and a React Testing Library cleanup setup file is added.

Results: `tsc` ok, `eslint` ok, `npm test` **5 files, 12 tests passed**, rebuild ok, `npx playwright test` **3 passed** again (test rows cleaned; 31 entities),
`check_docs.py` ok.

### Codex review of revision 1 at 32736a2

Compared d9e1980 through 32736a2. All four findings are resolved.

1. Pass. The server-only client uses generated v1 paths. The error mapper
   narrows generated ErrorBody details before constructing form feedback.
2. Pass. Create and alias conflicts link entity matches, including self-matches.
   Keyword IDs stay unlinked. Tests cover malformed details. The 400, 404,
   422 and unreachable-backend paths remain intact.
3. Pass. Next page preserves the opaque cursor, search, type and limit of 25.
4. Pass. Server actions refresh affected pages. Tests verify alias success
   refreshes both profile and catalog and conflict refreshes neither.
5. Pass. Inspected Playwright assertions for creation, duplicate navigation and
   adding a keyword to Undercover. Claude reported all three passed on revision 1.
   This offline review did not repeat the live suite or font-dependent build.
6. Pass. ARCHITECTURE status and section 8 distinguish Node from Compose.

Offline checks in frontend ran with npm offline mode enabled.
`npm.cmd run typecheck` and `npm.cmd run lint` both exited 0 without diagnostics.
`npm.cmd test` reported 5 files passed, 12 tests passed. From the repository root,
`backend/.venv/Scripts/python.exe scripts/check_docs.py` printed
`docs lint: ok (24 files checked)`.

**Decision** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)
