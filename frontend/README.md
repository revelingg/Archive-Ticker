# Archive Ticker: frontend

> **Status:** M5 slice UI (Briefing, Index, Dossier, Sources) on M2's catalog; in review (FE-004) · see [docs/ROADMAP.md](../docs/ROADMAP.md) and [docs/FRONTEND_DESIGN_SYSTEM.md](../docs/FRONTEND_DESIGN_SYSTEM.md).

This is a Next.js 16 app (App Router, Cache Components) with TypeScript and Tailwind 4.
Read `AGENTS.md` first: this Next.js version differs from older ones, and its docs are
bundled in `node_modules/next/dist/docs/`.

## How it talks to the backend

- **Reads:** server components call the API server-side. Each uncached read sits inside
  `<Suspense>`.
- **Writes:** server actions (`src/app/catalog/actions.ts`).
- **Pages:** `/` Briefing, `/index` Index, `/index/[entityId]` Dossier, `/sources` Sources, `/catalog` Catalog. Formatting and the missing-data rules live in `src/lib/format.ts`; trend params and chart data in `src/lib/trends.ts`.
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
npm run e2e            # Playwright, against a running UI and API; writes "E2E Test Label …" rows
```

The failure test needs a second UI instance whose backend is unreachable. Without it,
that test is skipped:

```bash
API_BASE_URL=http://127.0.0.1:9 npm start -- -p 3001 &   # a UI with no backend
E2E_DOWN_BASE_URL=http://127.0.0.1:3001 npm run e2e
```

The e2e suite creates clearly labelled `E2E Test Label …` entities and `undercover e2e …`
keywords in the local database. Delete them afterwards if you want a clean catalog.
