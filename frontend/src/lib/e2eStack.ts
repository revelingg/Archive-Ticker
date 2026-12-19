// Node-only helpers for the writing e2e stack (FE-008). Not imported by the app.
import { spawn, type ChildProcess, type SpawnOptions } from "node:child_process";
import net from "node:net";

export type Spec = { name: string; cmd: string; args: string[]; port: number; options?: SpawnOptions };
type Running = { spec: Spec; child: ChildProcess; done: Promise<number | null>; output: string[] };

/** True when nothing listens on 127.0.0.1:port (a probe server can bind it). */
export function portFree(port: number): Promise<boolean> {
  return new Promise((resolve) => {
    const s = net.createServer();
    s.once("error", () => resolve(false));
    s.listen(port, "127.0.0.1", () => s.close(() => resolve(true)));
  });
}

/** Spawn with exit and error handling attached immediately, so an early exit is never missed. */
function start(spec: Spec): Running {
  const output: string[] = [];
  const child = spawn(spec.cmd, spec.args, { ...spec.options, stdio: ["pipe", "pipe", "pipe"] });
  const done = new Promise<number | null>((resolve) => {
    child.once("exit", (code) => resolve(code));
    child.once("error", (e) => {
      output.push(`spawn error: ${e.message}`);
      resolve(-1);
    });
  });
  for (const stream of [child.stdout, child.stderr]) stream?.on("data", (d: Buffer) => output.push(d.toString()));
  return { spec, child, done, output };
}

async function ready(run: Running, url: string, evidence: (out: string) => boolean, timeoutMs: number) {
  let exited = false;
  void run.done.then(() => (exited = true));
  const until = Date.now() + timeoutMs;
  while (Date.now() < until) {
    if (exited) throw new Error(`${run.spec.name} exited before it was ready: ${run.output.join("").slice(-400)}`);
    if (evidence(run.output.join(""))) {
      try {
        if ((await fetch(url)).ok) return;
      } catch {
        // not listening yet
      }
    }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error(`${run.spec.name} was not ready within ${timeoutMs / 1000}s`);
}

/** Stop gracefully: close stdin (the launcher's stop channel), then kill after a bounded wait. Reports abnormal exits. */
async function stop(run: Running, graceMs: number): Promise<string | null> {
  if (run.child.exitCode === null && run.child.signalCode === null) {
    run.child.stdin?.end();
    if (run.spec.name !== "api") run.child.kill();
  }
  const timer = setTimeout(() => run.child.kill(), graceMs);
  const code = await run.done;
  clearTimeout(timer);
  return code === 0 || code === null || run.spec.name !== "api" ? null : `${run.spec.name} exited with code ${code}`;
}

/**
 * Start the disposable API and a UI bound to it. Refuses occupied ports (another server could receive the
 * writes), requires the launcher to print its at_e2e database name, and returns a bounded teardown.
 */
export async function startStack(api: Spec, ui: Spec, timeoutMs = 90_000, graceMs = 30_000) {
  for (const s of [api, ui]) {
    if (!(await portFree(s.port))) throw new Error(`port ${s.port} (${s.name}) is already in use; refusing to start`);
  }
  const runs: Running[] = [];
  const teardown = async () => {
    const problems = (await Promise.all(runs.map((r) => stop(r, graceMs)))).filter(Boolean);
    if (problems.length) throw new Error(problems.join("; "));
  };
  try {
    const a = start(api);
    runs.push(a);
    await ready(a, `http://127.0.0.1:${api.port}/api/v1/health`, (out) => /at_e2e_[0-9a-f]{32}/.test(out), timeoutMs);
    const u = start(ui);
    runs.push(u);
    await ready(u, `http://127.0.0.1:${ui.port}/catalog`, () => true, timeoutMs);
  } catch (e) {
    await teardown().catch(() => undefined);
    throw e;
  }
  return teardown;
}
