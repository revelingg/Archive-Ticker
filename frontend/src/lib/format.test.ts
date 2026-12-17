import { describe, expect, it } from "vitest";
import { age, humanize, showChange, showNumber } from "./format";

describe("showNumber", () => {
  it("renders a measured zero as 0, never as missing", () => {
    expect(showNumber(0)).toEqual({ text: "0", missing: false });
  });
  it("renders null as a dash with a reason, never 0", () => {
    expect(showNumber(null, "insufficient_peers")).toEqual({
      text: "—",
      missing: true,
      reason: "Not enough comparable entities yet",
    });
    expect(showNumber(undefined).reason).toBe("Insufficient data");
  });
  it("rounds to the requested digits", () => {
    expect(showNumber(54.3478, null, 1).text).toBe("54.3");
  });
});

describe("showChange", () => {
  it("marks direction with a sign marker", () => {
    expect(showChange(17.39).text).toBe("▲+17.4%");
    expect(showChange(-3).text).toBe("▼−3.0%");
  });
  it("shows a measured flat change as 0.0%", () => {
    expect(showChange(0.01)).toEqual({ text: "0.0%", missing: false });
  });
  it("shows a missing change as a dash", () => {
    expect(showChange(null).missing).toBe(true);
  });
});

describe("age", () => {
  const now = new Date("2026-12-16T12:00:00Z");
  it("uses hours under two days and days after", () => {
    expect(age("2026-12-15T06:00:00Z", now)).toBe("30h");
    expect(age("2026-12-10T12:00:00Z", now)).toBe("6d");
    expect(age("2026-12-16T11:50:00Z", now)).toBe("10m");
  });
});

it("humanizes codes", () => {
  expect(humanize("social_discussion")).toBe("Social discussion");
});
