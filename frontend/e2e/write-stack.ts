import { spawn, type ChildProcess } from "node:child_process";
import { once } from "node:events";
import path from "node:path";

const API = "http://127.0.0.1:8010";
const UI = "http://127.0.0.1:3003";

async function waitFor(url: string, child: ChildProcess, seconds = 90) {
  for (let i = 0; i < seconds * 2; i++) {
    if (child.exitCode !== null) throw new Error(`${url}: process exited early (${child.exitCode})`);
    try {
      if ((await fetch(url)).ok) return;
    } catch {
      // not up yet
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`${url} did not start in ${seconds}s`);
}

/** Start the disposable API (BE-014) and a UI bound to it; the returned teardown stops both cleanly. */
export default async function writeStack() {
  const backend = path.resolve(process.cwd(), "..", "backend");
  const python =
    process.env.E2E_PYTHON ??
    path.join(backend, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  // --stop-on-eof: closing stdin is the graceful stop, so the throwaway database is dropped even on Windows.
  const api = spawn(python, ["-m", "tests.e2e_stack", "--port", "8010", "--stop-on-eof"], {
    cwd: backend,
    stdio: ["pipe", "inherit", "inherit"],
  });
  const ui = spawn(process.execPath, [require.resolve("next/dist/bin/next"), "start", "-p", "3003", "-H", "127.0.0.1"], {
    cwd: process.cwd(),
    env: { ...process.env, API_BASE_URL: API },
    stdio: "inherit",
  });
  try {
    await waitFor(`${API}/api/v1/health`, api);
    await waitFor(`${UI}/catalog`, ui);
  } catch (e) {
    ui.kill();
    api.stdin?.end();
    throw e;
  }
  return async () => {
    ui.kill();
    api.stdin?.end();
    const timer = setTimeout(() => api.kill(), 30_000); // last resort only; the EOF path drops the database
    await once(api, "exit");
    clearTimeout(timer);
  };
}
