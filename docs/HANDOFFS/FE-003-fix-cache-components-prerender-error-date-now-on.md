# FE-003: Fix Cache Components prerender error (Date.now) on catalog pages; allow 127.0.0.1 dev HMR

Task card: [docs/AGENT_QUEUE/FE-003.md](../AGENT_QUEUE/FE-003.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** The owner reported an error thrown constantly
  in the `next dev` terminal, under `CatalogResults`. The dev log shows: `Route
  "/catalog": Next.js encountered the unstable value Date.now() while prerendering`,
  also on `/catalog/[id]`. A second issue in the same log: HMR requests from
  `127.0.0.1` were blocked.
- **Root cause:** with Cache Components, the prerender pass evaluates the
  Suspense-wrapped data components. The API read (openapi-fetch and undici) reads the
  clock and random values. `searchParams` and `params` alone did not stop that
  evaluation.
- **Fix:** `await io()` (from `next/cache`) at the top of `CatalogResults` and
  `Profile`, per the bundled docs (`messages/blocking-prerender-current-time.md`,
  `functions/io.md`). Plus `allowedDevOrigins: ["127.0.0.1"]` in `next.config.ts`.
- **Acceptance criteria:**
  1. After the change, requests to `/catalog` and `/catalog/{id}` on the running dev
     server produce **no** new error lines in `.next/dev/logs/next-development.log`.
     Verified by Claude (0 new lines).
  2. tsc, eslint, and vitest pass.
  3. The change follows the bundled Next 16 docs (Codex checks).
- **Branch/worktree expectations:** `claude/FE-002-frontend-shell` (M2 is not yet
  merged).
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`: a two-line bug fix.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** As in the brief. Results: tsc ok, eslint ok, vitest 12 passed, dev log 0 new errors after requests.
- **Docs updated:** none needed. It is an implementation detail inside the existing ARCHITECTURE description of the Suspense-wrapped reads.

## 5. Review (written by reviewer: codex)

- **Inspection** — Reviewed `git show HEAD -- frontend` at 3154c77, both catalog Suspense boundaries, next.config.ts and the bundled Next 16.5.1 documentation.
- **Criterion 1** — Claude reported zero new errors after requesting both routes. The available development log contains zero ERROR entries. I relied on Claude's request evidence because this run prohibits network access.
- **Criterion 2** — In frontend, `npm.cmd run typecheck` (tsc --noEmit) and `npm.cmd run lint` (eslint) completed without diagnostics. `npm.cmd test` reported 5 files passed and 12 tests passed.
- **Criterion 3** — Both components await io() inside Suspense before any API work, as documented in functions/io.md and blocking-prerender-current-time.md. The dev origin matches the hostname-only form in allowedDevOrigins.md and adds only 127.0.0.1.
- **Docs** — The server-side read architecture and API contracts remain current. `backend\.venv\Scripts\python.exe scripts/check_docs.py` reported `docs lint: ok (24 files checked)`.
- **Decision** — Accepted. No blocking or non-blocking findings.

## 6. Closure (written by user, or recorded on the user's behalf)
