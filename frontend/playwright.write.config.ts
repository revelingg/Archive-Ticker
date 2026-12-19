import { defineConfig } from "@playwright/test";

// Writing e2e (catalog) never touches the owner's database: global setup starts the BE-014 disposable
// API + PostgreSQL database and a UI pointed at it, and teardown drops them (`npm run build` first).
export default defineConfig({
  testDir: "e2e",
  testMatch: ["catalog.spec.ts"],
  globalSetup: "./e2e/write-stack.ts",
  use: { baseURL: "http://127.0.0.1:3003" },
  workers: 1,
});
