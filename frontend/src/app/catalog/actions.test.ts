import { beforeEach, describe, expect, it, vi } from "vitest";

const revalidatePath = vi.fn();
const POST = vi.fn();
vi.mock("next/cache", () => ({ revalidatePath: (p: string) => revalidatePath(p) }));
vi.mock("@/lib/api/client", () => ({ api: { POST: (...a: unknown[]) => POST(...a), PATCH: vi.fn() } }));
import { addAlias } from "./actions";

describe("addAlias", () => {
  beforeEach(() => {
    revalidatePath.mockClear();
    POST.mockReset();
  });

  it("revalidates the profile and catalog search on success", async () => {
    POST.mockResolvedValue({ data: { id: "a1" }, error: undefined });
    const form = new FormData();
    form.set("alias", "N(N)");
    expect(await addAlias("e1", null, form)).toEqual({ ok: true });
    expect(revalidatePath.mock.calls.map((c) => c[0])).toEqual(["/catalog/e1", "/catalog"]);
  });

  it("does not revalidate on a conflict", async () => {
    POST.mockResolvedValue({ data: undefined, error: { error: { code: "conflict", message: "x", details: [], request_id: "r" } } });
    const form = new FormData();
    form.set("alias", "dup");
    const r = await addAlias("e1", null, form);
    expect(r.ok).toBe(false);
    expect(revalidatePath).not.toHaveBeenCalled();
  });
});
