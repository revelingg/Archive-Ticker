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

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

## 6. Closure (written by user, or recorded on the user's behalf)
