import { defineConfig } from "@playwright/test";

// Read-only e2e against the running local stack: `docker compose up -d` (API) and `npm run build && npm start` (UI).
// Writing specs (catalog) run on a disposable stack instead: see playwright.write.config.ts.
export default defineConfig({
  testDir: "e2e",
  testIgnore: ["catalog.spec.ts"],
  use: { baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:3000" },
  workers: 1,
});
