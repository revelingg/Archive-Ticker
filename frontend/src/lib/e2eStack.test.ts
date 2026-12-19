// @vitest-environment node
import net from "node:net";
import { afterEach, describe, expect, it } from "vitest";
import { portFree, startStack, type Spec } from "./e2eStack";

// Fake children: tiny node HTTP servers standing in for the launcher and the UI. "BOUND" is printed only after
// listen() succeeds (the real children print uvicorn's "running on" line and Next's "Ready in").
type Fake = { name?: boolean; bound?: boolean; exitOnEof?: boolean; crash?: number; exitAfterMs?: number; code?: number; delayMs?: number; hang?: boolean; ignoreTerm?: boolean };
const server = (port: number, o: Fake) => `
const http = require("http");
${o.crash !== undefined ? `process.exit(${o.crash});` : ""}
${o.name ? `console.log("at_e2e_" + "a".repeat(32));` : ""}
${o.ignoreTerm ? `process.on("SIGTERM", () => {});` : ""}
setTimeout(() => http.createServer((q, r) => { ${o.hang ? "return;" : ""} r.statusCode = 200; r.end("ok"); }).listen(${port}, "127.0.0.1", () => {
  ${o.bound === false ? "" : `console.log("BOUND ${port}");`}
  ${o.exitAfterMs ? `setTimeout(() => process.exit(${o.code ?? 2}), ${o.exitAfterMs});` : ""}
}), ${o.delayMs ?? 0});
${o.exitOnEof ? `process.stdin.on("end", () => process.exit(0));` : ""}
process.stdin.resume();
`;

let next = 40100 + Math.floor(Math.random() * 500);
const ports = () => [next++, next++];
const spec = (name: string, port: number, body: string, cmd = process.execPath): Spec => ({
  name,
  cmd,
  args: ["-e", body],
  port,
  ready: name === "api" ? /at_e2e_[0-9a-f]{32}[\s\S]*BOUND/ : /BOUND/,
});
const api = (port: number, o: Fake = {}) => spec("api", port, server(port, { name: true, exitOnEof: true, ...o }));
const ui = (port: number, o: Fake = {}) => spec("ui", port, server(port, o));
const occupied: net.Server[] = [];
afterEach(() => occupied.splice(0).forEach((s) => s.close()));

describe("startStack", () => {
  it("starts both, and teardown stops them so both ports are free again", async () => {
    const [a, u] = ports();
    const teardown = await startStack(api(a), ui(u), 10_000, 5_000);
    expect(await portFree(a)).toBe(false);
    await teardown();
    expect(await portFree(a)).toBe(true);
    expect(await portFree(u)).toBe(true);
  });

  it.each(["api", "ui"])("refuses to start when the %s port is already in use (writes could reach another server)", async (which) => {
    const [a, u] = ports();
    const s = net.createServer().listen(which === "api" ? a : u, "127.0.0.1");
    occupied.push(s);
    await new Promise((r) => s.once("listening", r));
    await expect(startStack(api(a), ui(u), 5_000, 2_000)).rejects.toThrow(/already in use/);
  });

  it("rejects a UI port that answers without the UI's own post-bind evidence (a listener that appeared after preflight)", async () => {
    const [a, u] = ports();
    await expect(startStack(api(a), ui(u, { bound: false }), 1_500, 2_000)).rejects.toThrow(/ui was not ready/);
    expect(await portFree(a)).toBe(true); // launcher stopped
  });

  it("requires the launcher's at_e2e evidence and its own bind, not just a healthy port", async () => {
    const [a, u] = ports();
    await expect(startStack(spec("api", a, server(a, { exitOnEof: true })), ui(u), 1_500, 2_000)).rejects.toThrow(/api was not ready/);
    expect(await portFree(a)).toBe(true);
  });

  it("fails fast on a missing executable", async () => {
    const [a, u] = ports();
    await expect(startStack(spec("api", a, "", "definitely-not-a-real-python-binary"), ui(u), 5_000, 2_000)).rejects.toThrow(
      /api exited before it was ready/,
    );
  });

  it("fails fast when the launcher exits during startup", async () => {
    const [a, u] = ports();
    await expect(startStack(spec("api", a, server(a, { crash: 3 })), ui(u), 5_000, 2_000)).rejects.toThrow(/api exited before/);
  });

  it("fails when the launcher dies while the UI is still starting", async () => {
    const [a, u] = ports();
    await expect(startStack(api(a, { exitAfterMs: 300, code: 2 }), ui(u, { delayMs: 1_500 }), 5_000, 2_000)).rejects.toThrow(
      /api exited before it was ready/,
    );
  });

  it("stops the launcher when the UI fails to start", async () => {
    const [a, u] = ports();
    await expect(startStack(api(a), ui(u, { crash: 1 }), 5_000, 2_000)).rejects.toThrow(/ui exited before/);
    expect(await portFree(a)).toBe(true);
  });

  it("does not hang when the launcher already exited before teardown, and reports the abnormal exit", async () => {
    const [a, u] = ports();
    const teardown = await startStack(api(a, { exitAfterMs: 600, code: 2 }), ui(u), 5_000, 2_000);
    await new Promise((r) => setTimeout(r, 900));
    await expect(teardown()).rejects.toThrow(/api exited with code 2; an at_e2e_ database may remain/);
  });

  it("reports a launcher that ignores the stop channel and had to be killed, within the bound", async () => {
    const [a, u] = ports();
    const teardown = await startStack(api(a, { exitOnEof: false }), ui(u), 5_000, 800);
    const t0 = Date.now();
    await expect(teardown()).rejects.toThrow(/did not stop within .* killed; an at_e2e_ database may remain/);
    expect(Date.now() - t0).toBeLessThan(5_000);
  });

  it("keeps a cleanup failure in the startup error", async () => {
    const [a, u] = ports();
    await expect(startStack(api(a, { exitOnEof: false }), ui(u, { crash: 1 }), 5_000, 800)).rejects.toThrow(
      /ui exited before it was ready[\s\S]*cleanup also failed: api did not stop/,
    );
  });

  it("bounds a readiness request that never answers", async () => {
    const [a, u] = ports();
    const t0 = Date.now();
    await expect(startStack(api(a, { hang: true }), ui(u), 3_000, 800)).rejects.toThrow(/api was not ready/);
    expect(Date.now() - t0).toBeLessThan(8_000);
  });

  it("hard-kills a launcher that ignores both EOF and SIGTERM, within the bound", async () => {
    const [a, u] = ports();
    const teardown = await startStack(api(a, { exitOnEof: false, ignoreTerm: true }), ui(u), 5_000, 800);
    const t0 = Date.now();
    await expect(teardown()).rejects.toThrow(/did not stop within/);
    expect(Date.now() - t0).toBeLessThan(5_000);
    expect(await portFree(a)).toBe(true);
  });
});
