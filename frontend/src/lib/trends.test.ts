import { describe, expect, it } from "vitest";
import {
  byFamily,
  dossierHref,
  indexHref,
  indexRetryHref,
  nextSort,
  pointStatus,
  readIndexParams,
  splitSeries,
  toChartRows,
  trendsQuery,
  type Series,
} from "./trends";

describe("readIndexParams", () => {
  it("defaults to -velocity and drops unknown values", () => {
    const p = readIndexParams({ sort: "bogus", label: "hot", band: "high" });
    expect(p.sort).toBe("-velocity");
    expect(p.label).toBeUndefined();
    expect(p.band).toBe("high");
  });
  it("keeps a valid ascending or descending sort", () => {
    expect(readIndexParams({ sort: "confidence" }).sort).toBe("confidence");
    expect(readIndexParams({ sort: "-change_7d" }).sort).toBe("-change_7d");
  });
  it("maps to the API query with array filters", () => {
    const q = trendsQuery(readIndexParams({ type: "designer", signal: "search_interest" }));
    expect(q.entity_type).toEqual(["designer"]);
    expect(q.signal_family).toEqual(["search_interest"]);
    expect(q.label).toBeUndefined();
  });
});

describe("indexHref and nextSort", () => {
  const p = readIndexParams({ label: "rising", cursor: "abc" });
  it("omits defaults and resets the cursor on change", () => {
    expect(indexHref(p, { sort: "-acceleration" })).toBe("/index?sort=-acceleration&label=rising");
    expect(indexHref(readIndexParams({}), {})).toBe("/index");
  });
  it("sorts descending first, then toggles", () => {
    expect(nextSort("-velocity", "confidence")).toBe("-confidence");
    expect(nextSort("-confidence", "confidence")).toBe("confidence");
    expect(nextSort("confidence", "confidence")).toBe("-confidence");
  });
});

const series = (family: string, points: [string, number | null][], metric = "m"): Series => ({
  source: { id: "x", name: "src" },
  metric_name: metric,
  signal_family: family,
  unit: "index",
  geography: null,
  language: null,
  methodology_version: "v0",
  window_seconds: null,
  points: points.map(([measured_at, value]) => ({
    measured_at,
    value,
    quality_status: value === null ? "unknown" : "measured",
    value_nature: "raw",
    collected_at: measured_at,
  })),
});

describe("toChartRows", () => {
  it("keeps null values as breaks, never zero", () => {
    const { rows } = toChartRows([series("search_interest", [["2026-01-01", 5], ["2026-01-08", null], ["2026-01-15", 7]])]);
    expect(rows.map((r) => r.s0)).toEqual([5, null, 7]);
  });
  it("inserts a break where the time gap exceeds twice the usual step", () => {
    const { rows } = toChartRows([
      series("search_interest", [["2026-01-01", 1], ["2026-01-08", 2], ["2026-01-15", 3], ["2026-03-01", 4]]),
    ]);
    expect(rows.map((r) => r.s0)).toEqual([1, 2, 3, null, 4]);
  });
  it("puts several series of one family on a shared axis", () => {
    const { rows, lines } = toChartRows([
      series("social_discussion", [["2026-01-01", 1]], "a"),
      series("social_discussion", [["2026-01-01", 2]], "b"),
    ]);
    expect(lines.map((l) => l.key)).toEqual(["s0", "s1"]);
    expect(rows).toEqual([{ t: Date.parse("2026-01-01"), s0: 1, s1: 2 }]);
  });
});

it("orders families search, social, video, then others", () => {
  const fams = byFamily([series("video_attention", []), series("zeta", []), series("search_interest", [])]).map(
    ([f]) => f,
  );
  expect(fams).toEqual(["search_interest", "video_attention", "zeta"]);
});

it("charts only series with two or more measured points", () => {
  const two = series("search_interest", [["2026-01-01", 1], ["2026-01-08", 2]]);
  const one = series("social_discussion", [["2026-01-01", 9]]);
  const nulls = series("social_discussion", [["2026-01-01", null], ["2026-01-08", 3]]);
  const { charted, snapshots } = splitSeries([two, one, nulls]);
  expect(charted).toEqual([two]);
  expect(snapshots).toEqual([one, nulls]);
});

describe("pointStatus", () => {
  const now = new Date("2026-12-16T23:00:00Z");
  const point = (quality_status: string, collected_at: string, value: number | null = 0) => ({
    measured_at: collected_at,
    value,
    quality_status,
    value_nature: "raw",
    collected_at,
  });
  it("flags a measured zero as stale when collected beyond the source cadence", () => {
    expect(pointStatus(point("measured", "2026-12-15T08:00:00Z"), 24, now)).toEqual({
      quality: "measured",
      partial: false,
      stale: true,
      age: "39h",
    });
  });
  it("flags partial quality on a fresh point", () => {
    const s = pointStatus(point("partial", "2026-12-16T20:00:00Z", 52), 24, now);
    expect(s.partial).toBe(true);
    expect(s.stale).toBe(false);
  });
  it("reports staleness as unknown when cadences failed to load", () => {
    expect(pointStatus(point("measured", "2026-12-15T08:00:00Z"), undefined, now, false).stale).toBeNull();
  });
  it("does not guess staleness without a cadence", () => {
    expect(pointStatus(point("measured", "2026-01-01T00:00:00Z"), null, now).stale).toBe(false);
  });
});

it("keeps each point's quality for the chart tooltip", () => {
  const s = series("search_interest", [["2026-01-01", 5], ["2026-01-08", 0]]);
  s.points[0].quality_status = "partial";
  const { lines } = toChartRows([s]);
  expect(lines[0].quality).toEqual({ [Date.parse("2026-01-01")]: "partial", [Date.parse("2026-01-08")]: "measured" });
});

describe("retry links keep the failed view", () => {
  it("index retry keeps filters, sort and cursor", () => {
    const p = readIndexParams({ sort: "-confidence", label: "rising", cursor: "c2" });
    expect(indexRetryHref(p)).toBe("/index?sort=-confidence&label=rising&cursor=c2");
  });
  it("dossier retry keeps the period", () => {
    expect(dossierHref("abc", "30d")).toBe("/index/abc?period=30d");
  });
});
