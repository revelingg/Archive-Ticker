import { describe, expect, it } from "vitest";
import { conflictMatches, toActionError } from "./errors";

describe("toActionError", () => {
  it("maps the API error envelope", () => {
    const r = toActionError({
      error: { code: "conflict", message: "Duplicate catalog entry", details: [{ field: "canonical_name", issue: "duplicate", matches: ["abc"] }], request_id: "req_1" },
    });
    expect(r).toMatchObject({ ok: false, code: "conflict", message: "Duplicate catalog entry" });
    expect(conflictMatches(r)).toEqual(["abc"]);
  });

  it("treats a thrown network failure as unavailable", () => {
    const r = toActionError(new TypeError("fetch failed"));
    expect(r.code).toBe("unavailable");
    expect(conflictMatches(r)).toEqual([]);
  });
});
