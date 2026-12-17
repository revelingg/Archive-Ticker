import { describe, expect, it } from "vitest";
import type { ScoreSet, Series, TrendRow } from "./trends";
import { plottable, pickForRange, RANGES, buildSummary, confidenceWord, inRange, isDisplayScale, labelWord, onDisplayScale, pickSearchSeries, rankBoard, searchAxis, topHashtags } from "./words";

const scores = (over: Partial<ScoreSet> = {}): ScoreSet => ({
  change_14d: 17.39,
  seasonal_context: "seasonal",
  popularity: null,
  velocity: 54,
  acceleration: null,
  confidence: 22,
  confidence_band: "low",
  label: "stable",
  window_start: "2026-12-01T00:00:00Z",
  window_end: "2026-12-15T00:00:00Z",
  calculated_at: "2026-12-15T00:00:00Z",
  score_version: "v0",
  missing_signals: ["social_discussion", "video_attention"],
  ...over,
});

const series = (family: string, metric: string, pts: [string, number | null][]): Series => ({
  source: { id: "x", name: "internal_provider" },
  metric_name: metric,
  signal_family: family,
  unit: "count",
  geography: null,
  language: null,
  methodology_version: "v0",
  window_seconds: null,
  points: pts.map(([measured_at, value]) => ({ measured_at, value, quality_status: "measured", value_nature: "raw", collected_at: measured_at })),
});

describe("buildSummary", () => {
  const data = [
    series("search_interest", "trends_interest_index", [["2026-11-01", 50], ["2026-12-14", 90]]),
    series("social_discussion", "instagram_posts_count", [["2026-12-15", 20]]),
    series("video_attention", "tiktok_videos_count", [["2026-12-15", 20]]),
    series("video_attention", "tiktok_plays_sum", [["2026-12-15", 2194905]]),
  ];
  const text = buildSummary({
    name: "Dior Jeans",
    scores: scores(),
    series: data,
    postTexts: ["dm to buy #dior #hedislimane", "#hedislimane #ss06 denim", null],
  }).join(" ");

  it("explains the movement in plain words", () => {
    expect(text).toContain("Dior Jeans is holding steady: searches are up 17.4% over the last two weeks");
    expect(text).toContain("in line with the usual pattern for this time of year");
    expect(text).toContain("20 recent social posts and 20 videos mentioned it, with about 2.2M video views");
    expect(text).toContain("Posts keep coming back to #hedislimane");
    expect(text).toContain("Social posts and video views aren't counted in the score yet");
    expect(text).toContain("early signal");
  });
  it("never leaks provider, metric or code names", () => {
    expect(text).not.toMatch(/internal_provider|apify|instagram_|tiktok_|insufficient_|_/);
  });
  it("says plainly when there isn't enough data, without inventing a direction", () => {
    const t = buildSummary({
      name: "Saint Laurent",
      scores: scores({ label: "insufficient_data", change_14d: null, velocity: null }),
      series: [series("search_interest", "trends_interest_index", [["2025-09-14", 30], ["2026-12-06", 28]])],
      postTexts: [],
    }).join(" ");
    expect(t).toContain("There isn't enough recent data to call a direction for Saint Laurent yet.");
    expect(t).toContain("Search history goes back to September 2025");
    expect(t).not.toMatch(/\b(up|down) \d/); // no invented direction
  });
});

it("ranks hashtags by how many posts use them, counting each post once", () => {
  expect(topHashtags(["#dior #dior #kva", "#kva #ss06", "#kva", "#ab"], 2)).toEqual(["#kva", "#dior"]); // #ab is too short
  expect(topHashtags(["no tags", null])).toEqual([]);
});

it("words labels and confidence for people", () => {
  expect(labelWord("insufficient_data")).toBe("Not enough data yet");
  expect(confidenceWord("low")).toBe("Early signal");
  expect(confidenceWord(null)).toBe("—");
});

it("ranks scored rows by momentum and puts unscored rows last", () => {
  const row = (name: string, label: ScoreSet["label"], velocity: number | null) =>
    ({ entity: { canonical_name: name }, scores: scores({ label, velocity }) }) as unknown as TrendRow;
  const ranked = rankBoard([row("A", "insufficient_data", null), row("B", "stable", 40), row("C", "rising", 70)]);
  expect(ranked.map((r) => r.entity.canonical_name)).toEqual(["C", "B", "A"]);
});

it("charts the search series with the most recent point", () => {
  const old = series("search_interest", "m", [["2026-09-01", 1], ["2026-12-01", 2]]);
  const recent = series("search_interest", "m", [["2026-11-15", 1], ["2026-12-15", 2]]);
  expect(pickSearchSeries([old, recent, series("social_discussion", "m", [["2026-12-20", 1]])])).toBe(recent);
  expect(pickSearchSeries([])).toBeNull();
  const empty = series("search_interest", "m", [["2026-12-10", null], ["2026-12-20", null]]);
  expect(pickSearchSeries([old, empty])).toBe(old); // an empty refresh never wins
});

it("filters chart rows to a range ending at the latest point", () => {
  const day = 86_400_000;
  const rows = [0, 10, 40, 100].map((d) => ({ t: d * day }));
  expect(inRange(rows, 31).map((r) => r.t / day)).toEqual([100]);
  expect(inRange(rows, 92).map((r) => r.t / day)).toEqual([10, 40, 100]);
  expect(inRange(rows, Infinity)).toHaveLength(4);
});

it("drops platform, provider, API and metric tags, in any case, and keeps fashion tags", () => {
  const tags = topHashtags([
    "#GoogleTrends #TikTok #hedislimane #FYP #ApifyAPI",
    "#Instagram_Posts_Count #HEDISLIMANE #ss06 #Apify #GoogleTrendsAPI #TikTokShop",
    "#reels #ss06 #APIdata",
  ]);
  expect(tags).toEqual(["#hedislimane", "#ss06"]);
});

describe("buildSummary grounding", () => {
  const insufficient = scores({ label: "insufficient_data", change_14d: null, velocity: null });
  it("ignores null-only search series and does not claim a history start", () => {
    const t = buildSummary({
      name: "X",
      scores: insufficient,
      series: [series("search_interest", "m", [["2026-12-01", null], ["2026-12-08", null]])],
      postTexts: [],
    }).join(" ");
    expect(t).toContain("No search history has been collected for it yet.");
    expect(t).not.toContain("goes back to");
  });
  it("with social data but no search history, reports the social scan instead of 'nothing collected'", () => {
    const t = buildSummary({
      name: "X",
      scores: insufficient,
      series: [series("social_discussion", "instagram_posts_count", [["2026-12-15", 12]])],
      postTexts: ["#kapital #boro"],
    }).join(" ");
    expect(t).toContain("In the latest scan, 12 recent social posts mentioned it.");
    expect(t).toContain("#kapital");
    expect(t).not.toMatch(/Nothing has been collected/);
  });
  it("makes no claim about what was collected when the observations read failed", () => {
    const t = buildSummary({ name: "X", scores: insufficient, series: null, postTexts: [] }).join(" ");
    expect(t).toBe("There isn't enough recent data to call a direction for X yet.");
  });
  it("never promises recovery after a next collection", () => {
    const t = buildSummary({
      name: "X",
      scores: insufficient,
      series: [series("search_interest", "m", [["2025-09-14", 30], ["2026-12-06", 28]])],
      postTexts: [],
    }).join(" ");
    expect(t).not.toMatch(/next collection|will update|incomplete/);
  });
});

it("charts search on the 0–100 display scale and never mixes it with raw sums", () => {
  const s = series("search_interest", "trends_interest_index", [["2026-12-01", 174], ["2026-12-08", 120], ["2026-12-15", 90]]);
  s.points[0].display_index = 58;
  s.points[1].display_index = 40;
  s.points[2].display_index = null; // invalid denominator: a gap, not the raw 90
  const social = series("social_discussion", "instagram_posts_count", [["2026-12-15", 20]]);
  const [search, untouched] = onDisplayScale([s, social]);
  expect(search.points.map((p) => p.value)).toEqual([58, 40, null]);
  expect(untouched).toBe(social);
  const raw = series("search_interest", "m", [["2026-12-01", 30]]);
  expect(onDisplayScale([raw])[0]).toBe(raw); // no display_index anywhere: raw kept
});

it("pins display-scale charts to 0–100 and gives raw sums above 100 an honest automatic axis", () => {
  const raw = series("search_interest", "trends_interest_index", [["2026-12-01", 174], ["2026-12-08", 120]]);
  expect(isDisplayScale(raw)).toBe(false);
  expect(onDisplayScale([raw])[0].points.map((p) => p.value)).toEqual([174, 120]); // raw value preserved
  const rawAxis = searchAxis(false);
  expect(rawAxis.allowDataOverflow).toBe(false);
  expect(rawAxis.domain).toEqual([0, "auto"]);
  expect(rawAxis.caption).toContain("can exceed 100");
  const displayAxis = searchAxis(true);
  expect(displayAxis).toMatchObject({ domain: [0, 100], allowDataOverflow: true });
  expect(displayAxis.caption).toContain("0–100");
});

describe("pickForRange: each range button shows the series that covers it", () => {
  const day = 86_400_000;
  const end = Date.parse("2026-12-15");
  const daily = { rows: [], dataKey: "d", display: true, start: end - 30 * day, end }; // one month, daily
  const weekly = { rows: [], dataKey: "w", display: true, start: end - 5 * 365 * day, end: end - 2 * day }; // five years
  const opts = [daily, weekly];
  const days = (k: string) => RANGES.find((r) => r.key === k)!.days;
  it("uses the recent daily series for 2W and 1M", () => {
    expect(RANGES.map((r) => r.label)).toEqual(["2W", "1M", "3M", "1Y", "All"]);
    expect(pickForRange(opts, days("2w"))).toBe(daily);
    expect(pickForRange(opts, days("1m"))).toBe(daily);
  });
  it("switches to the long weekly history for 3M, 1Y and All", () => {
    expect(pickForRange(opts, days("3m"))).toBe(weekly);
    expect(pickForRange(opts, days("1y"))).toBe(weekly);
    expect(pickForRange(opts, days("all"))).toBe(weekly);
  });
  it("falls back to the longest series when nothing spans the range, and handles none", () => {
    expect(pickForRange([daily], days("1y"))).toBe(daily);
    expect(pickForRange([], 14)).toBeNull();
  });
});

describe("plottable edges", () => {
  const day = 86_400_000;
  const t0 = Date.parse("2026-11-01");
  it("trims trailing nulls so coverage ends at the last real value, keeping internal gaps", () => {
    const rows = [
      { t: t0, k: 10 },
      { t: t0 + day, k: null },
      { t: t0 + 2 * day, k: 12 },
      { t: t0 + 40 * day, k: null },
      { t: t0 + 58 * day, k: null },
    ];
    const p = plottable(rows, "k")!;
    expect(p.end).toBe(t0 + 2 * day);
    expect(p.rows.map((r) => r.k)).toEqual([10, null, 12]);
  });
  it("a November-only daily series no longer outranks weekly data ending in late December for 2W", () => {
    const daily = plottable([{ t: t0, k: 1 }, { t: t0 + 29 * day, k: 2 }, { t: t0 + 58 * day, k: null }], "k")!;
    const weekly = plottable([{ t: t0 - 300 * day, k: 5 }, { t: t0 + 58 * day, k: 6 }], "k")!;
    const opts = [
      { rows: daily.rows, dataKey: "k", display: true, start: daily.start, end: daily.end },
      { rows: weekly.rows, dataKey: "k", display: true, start: weekly.start, end: weekly.end },
    ];
    expect(pickForRange(opts, 14)!.end).toBe(weekly.end);
  });
  it("returns null for fewer than two plotted values", () => {
    expect(plottable([{ t: t0, k: 1 }, { t: t0 + day, k: null }], "k")).toBeNull();
  });
});
