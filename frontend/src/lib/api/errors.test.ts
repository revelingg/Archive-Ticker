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

describe("toActionError narrowing", () => {
  it("drops malformed detail values instead of trusting them", () => {
    const r = toActionError({
      error: { code: "conflict", message: "x", request_id: "r", details: [{ field: 7, issue: null, matches: ["ok-id", 3, null] }, "junk", null] },
    });
    expect(r.details).toEqual([{ field: null, issue: null, matches: ["ok-id"] }]);
    expect(conflictMatches(r)).toEqual(["ok-id"]);
  });

  it("handles a missing details array", () => {
    const r = toActionError({ error: { code: "bad_request", message: "Bad cursor", request_id: "r" } });
    expect(r).toMatchObject({ code: "bad_request", details: [] });
  });
});
