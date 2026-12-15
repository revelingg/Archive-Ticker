import { defineConfig } from "@playwright/test";

// E2E against a running stack: `docker compose up -d` (API) and `npm run build && npm start` (UI).
export default defineConfig({
  testDir: "e2e",
  use: { baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:3000" },
  workers: 1,
});
