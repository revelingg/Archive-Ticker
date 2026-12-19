// Node-only helpers for the writing e2e stack (FE-008). Not imported by the app.
import { spawn, type ChildProcess, type SpawnOptions } from "node:child_process";
import net from "node:net";

/** `ready`: output the child prints only after it has bound its own port (post-bind evidence). */
export type Spec = { name: string; cmd: string; args: string[]; port: number; ready: RegExp; options?: SpawnOptions };
type Running = { spec: Spec; child: ChildProcess; done: Promise<number | null>; output: string[]; exited: boolean };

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
  const run = { spec, child, output, exited: false } as Running;
  run.done = new Promise<number | null>((resolve) => {
    child.once("exit", (code) => {
      run.exited = true;
      resolve(code);
    });
    child.once("error", (e) => {
      output.push(`spawn error: ${e.message}`);
      run.exited = true;
      resolve(-1);
    });
  });
  for (const stream of [child.stdout, child.stderr]) stream?.on("data", (d: Buffer) => output.push(d.toString()));
  return run;
}

/** Wait for post-bind evidence and an answering URL, while every running child stays alive. */
async function ready(run: Running, url: string, alive: Running[], timeoutMs: number) {
  const until = Date.now() + timeoutMs;
  while (Date.now() < until) {
    const dead = alive.find((r) => r.exited);
    if (dead) throw new Error(`${dead.spec.name} exited before it was ready: ${dead.output.join("").slice(-400)}`);
    if (run.spec.ready.test(run.output.join(""))) {
      try {
        const answered = (await fetch(url, { signal: AbortSignal.timeout(2_000) })).ok; // a hung request can't stall setup
        const late = alive.find((r) => r.exited); // a child may die between the evidence and the answer
        if (late) throw new Error(`${late.spec.name} exited before it was ready: ${late.output.join("").slice(-400)}`);
        if (answered) return;
      } catch (e) {
        if (e instanceof Error && e.message.includes("exited before it was ready")) throw e;
        // not answering yet
      }
    }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error(`${run.spec.name} was not ready within ${timeoutMs / 1000}s`);
}

/**
 * Stop gracefully: close stdin (the launcher's stop channel), kill the UI, and kill anything still running
 * after a bounded wait. A forced or abnormal launcher exit is reported: its database may be left behind.
 */
async function stop(run: Running, graceMs: number): Promise<string | null> {
  let forced = false;
  if (!run.exited) {
    run.child.stdin?.end();
    if (run.spec.name !== "api") run.child.kill();
  }
  const timer = setTimeout(() => {
    forced = true;
    run.child.kill("SIGKILL"); // a hard kill on every platform, so the bound holds even if SIGTERM is handled
  }, graceMs);
  const code = await run.done;
  clearTimeout(timer);
  if (run.spec.name !== "api") return null;
  if (forced) return `api did not stop within ${graceMs / 1000}s and was killed; an at_e2e_ database may remain`;
  return code === 0 ? null : `api exited with code ${code}; an at_e2e_ database may remain`;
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
    await ready(a, `http://127.0.0.1:${api.port}/api/v1/health`, runs, timeoutMs);
    const u = start(ui);
    runs.push(u);
    await ready(u, `http://127.0.0.1:${ui.port}/catalog`, runs, timeoutMs);
  } catch (e) {
    const cleanup = await teardown().then(
      () => "",
      (c: Error) => `; cleanup also failed: ${c.message}`,
    );
    throw new Error(`${(e as Error).message}${cleanup}`);
  }
  return teardown;
}
