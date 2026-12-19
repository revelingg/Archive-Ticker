// @vitest-environment node
import net from "node:net";
import { afterEach, describe, expect, it } from "vitest";
import { portFree, startStack, type Spec } from "./e2eStack";

// Fake children: tiny node HTTP servers standing in for the launcher and the UI.
const server = (port: number, opts: { name?: boolean; exitOnEof?: boolean; crash?: number; exitAfterMs?: number; code?: number }) => `
const http = require("http");
${opts.crash !== undefined ? `process.exit(${opts.crash});` : ""}
http.createServer((q, r) => { r.statusCode = 200; r.end("ok"); }).listen(${port}, "127.0.0.1", () => {
  ${opts.name ? `console.log("at_e2e_" + "a".repeat(32));` : ""}
  ${opts.exitAfterMs ? `setTimeout(() => process.exit(${opts.code ?? 2}), ${opts.exitAfterMs});` : ""}
});
${opts.exitOnEof ? `process.stdin.on("end", () => process.exit(0)); process.stdin.resume();` : ""}
`;

let next = 40100 + Math.floor(Math.random() * 500);
const ports = () => [next++, next++];
const spec = (name: string, port: number, body: string, cmd = process.execPath): Spec => ({ name, cmd, args: ["-e", body], port });
const occupied: net.Server[] = [];
afterEach(() => occupied.splice(0).forEach((s) => s.close()));

describe("startStack", () => {
  it("starts both, and teardown stops them so both ports are free again", async () => {
    const [a, u] = ports();
    const teardown = await startStack(spec("api", a, server(a, { name: true, exitOnEof: true })), spec("ui", u, server(u, {})), 10_000, 5_000);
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
    await expect(startStack(spec("api", a, server(a, { name: true, exitOnEof: true })), spec("ui", u, server(u, {})), 5_000, 2_000)).rejects.toThrow(
      /already in use/,
    );
  });

  it("fails fast on a missing executable", async () => {
    const [a, u] = ports();
    await expect(startStack(spec("api", a, "", "definitely-not-a-real-python-binary"), spec("ui", u, server(u, {})), 5_000, 2_000)).rejects.toThrow(
      /exited before it was ready/,
    );
  });

  it("fails fast when the launcher exits during startup", async () => {
    const [a, u] = ports();
    await expect(startStack(spec("api", a, server(a, { crash: 3 })), spec("ui", u, server(u, {})), 5_000, 2_000)).rejects.toThrow(/api exited before/);
  });

  it("stops the launcher when the UI fails to start", async () => {
    const [a, u] = ports();
    await expect(
      startStack(spec("api", a, server(a, { name: true, exitOnEof: true })), spec("ui", u, server(u, { crash: 1 })), 5_000, 2_000),
    ).rejects.toThrow(/ui exited before/);
    expect(await portFree(a)).toBe(true);
  });

  it("does not hang when the launcher already exited before teardown, and reports the abnormal exit", async () => {
    const [a, u] = ports();
    const teardown = await startStack(spec("api", a, server(a, { name: true, exitAfterMs: 400, code: 2 })), spec("ui", u, server(u, {})), 5_000, 2_000);
    await new Promise((r) => setTimeout(r, 800));
    await expect(teardown()).rejects.toThrow(/api exited with code 2/);
  });

  it("requires the launcher's at_e2e startup evidence, not just a healthy port", async () => {
    const [a, u] = ports();
    await expect(startStack(spec("api", a, server(a, { exitOnEof: true })), spec("ui", u, server(u, {})), 1_500, 2_000)).rejects.toThrow(/not ready/);
    expect(await portFree(a)).toBe(true);
  });
});
