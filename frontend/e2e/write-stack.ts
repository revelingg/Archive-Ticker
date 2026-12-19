import path from "node:path";
import { startStack } from "../src/lib/e2eStack";

/** Global setup for the writing e2e: the BE-014 disposable API (port 8010) and a UI bound to it (port 3003). */
export default async function writeStack() {
  const backend = path.resolve(process.cwd(), "..", "backend");
  const python =
    process.env.E2E_PYTHON ??
    path.join(backend, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  return startStack(
    // --stop-on-eof: closing stdin is the graceful stop, so the throwaway database is dropped even on Windows.
    {
      name: "api",
      cmd: python,
      args: ["-m", "tests.e2e_stack", "--port", "8010", "--stop-on-eof"],
      port: 8010,
      // Post-bind evidence: the at_e2e_ database name, then uvicorn's line once it has bound 8010.
      ready: /at_e2e_[0-9a-f]{32}[\s\S]*Uvicorn running on http:\/\/127\.0\.0\.1:8010/,
      options: { cwd: backend },
    },
    {
      name: "ui",
      cmd: process.execPath,
      args: [require.resolve("next/dist/bin/next"), "start", "-p", "3003", "-H", "127.0.0.1"],
      port: 3003,
      ready: /Ready in/, // printed by next start only after it has bound 3003
      options: { cwd: process.cwd(), env: { ...process.env, API_BASE_URL: "http://127.0.0.1:8010" } },
    },
  );
}
