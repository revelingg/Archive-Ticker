import { expect, it } from "vitest";
import { collectAll, type Read } from "./pages";

type P = Read<{ items: number[]; page: { next_cursor?: string | null } }>;
const pages: Record<string, P> = {
  start: { ok: true, data: { items: [1, 2], page: { next_cursor: "c2" } } },
  c2: { ok: true, data: { items: [99], page: { next_cursor: null } } },
};

it("follows every cursor so items on later pages are included", async () => {
  const res = await collectAll((c) => Promise.resolve(pages[c ?? "start"]));
  expect(res).toEqual({ ok: true, data: [1, 2, 99] });
});

it("fails the whole read when a later page fails, naming the page", async () => {
  const res = await collectAll((c) =>
    Promise.resolve(c ? ({ ok: false, status: 503, message: "busy" } as P) : pages.start),
  );
  expect(res.ok).toBe(false);
  expect(!res.ok && res.message).toBe("Page 2 failed to load: busy");
});
