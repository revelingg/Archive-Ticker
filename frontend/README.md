# Archive Ticker: frontend

> **Status:** M5 slice UI, reworked as a market board per D-016 (FE-005, accepted); M2 catalog · Last reviewed: 2026-12-19 (FE-008) · see [docs/ROADMAP.md](../docs/ROADMAP.md) and [docs/FRONTEND_DESIGN_SYSTEM.md](../docs/FRONTEND_DESIGN_SYSTEM.md).

This is a Next.js 16 app (App Router, Cache Components) with TypeScript and Tailwind 4.
Read `AGENTS.md` first: this Next.js version differs from older ones, and its docs are
bundled in `node_modules/next/dist/docs/`.

## How it talks to the backend

- **Reads:** server components call the API server-side. Each uncached read sits inside
  `<Suspense>`.
- **Writes:** server actions (`src/app/catalog/actions.ts`).
- **Pages:** `/` Board, `/index` Index (filters and sort), `/index/[entityId]` Detail, `/catalog` Catalog. User-facing wording (labels, confidence and the "Why it's trending" summary) lives in `src/lib/words.ts`; formatting and the missing-data rules in `src/lib/format.ts`; URL params and chart data in `src/lib/trends.ts`.
- **Never show provider, API or metric names to users** (D-016); an e2e test checks this.
- The browser never calls the backend directly, so there is no CORS setup and no
  exposed URL. `API_BASE_URL` defaults to `http://127.0.0.1:8000`.
- **Types:** `src/lib/api/schema.d.ts` is generated from the backend's OpenAPI schema,
  never hand-written. Regenerate it with `npm run gen:api` while the API is running.

## Commands

```bash
npm install
npm run dev            # http://127.0.0.1:3000 (start the API first: docker compose up -d)
npm run typecheck      # tsc
npm run lint           # eslint
npm test               # vitest unit and component tests
npm run build && npm start
npm run e2e            # read-only Playwright specs, against the running local UI and API
npm run e2e:write      # catalog (writing) specs on a disposable API + database (BE-014); needs `npm run build`
```

The failure test needs a second UI instance whose backend is unreachable. Without it,
that test is skipped:

```bash
API_BASE_URL=http://127.0.0.1:9 npm start -- -p 3001 &   # a UI with no backend
E2E_DOWN_BASE_URL=http://127.0.0.1:3001 npm run e2e
```

The writing specs never touch your database. `e2e:write` starts `python -m tests.e2e_stack --stop-on-eof`
(the API on port 8010, backed by a fresh `at_e2e_<uuid>` PostgreSQL database) and a UI on port 3003 bound to it.
It refuses to start if either port is already in use, and needs the launcher's printed `at_e2e_` name before testing. Teardown closes
the launcher's stdin, so the database is dropped, on Windows too. Set `E2E_PYTHON` if the backend virtualenv is
elsewhere. A force-killed run can leave one `at_e2e_…` database behind: find it by that prefix.