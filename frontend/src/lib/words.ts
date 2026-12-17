import type { ScoreSet, Series, TrendRow } from "./trends";

// Plain-language wording for end users (D-016): no internal codes, provider or metric names.

const LABEL_WORD: Record<ScoreSet["label"], string> = {
  emerging: "Emerging",
  rising: "Rising",
  accelerating: "Accelerating",
  stable: "Holding steady",
  cooling: "Cooling",
  declining: "Declining",
  peaking: "Peaking",
  fading: "Fading",
  insufficient_data: "Not enough data yet",
};
export const labelWord = (label: ScoreSet["label"]) => LABEL_WORD[label];

/** Up, down or flat tone of a label, used for colour (always paired with words or arrows). */
export function labelTone(label: ScoreSet["label"]): "up" | "down" | "flat" {
  if (["emerging", "rising", "accelerating", "peaking"].includes(label)) return "up";
  if (["cooling", "declining", "fading"].includes(label)) return "down";
  return "flat";
}

export function confidenceWord(band: ScoreSet["confidence_band"]): string {
  return band === "high" ? "Strong signal" : band === "medium" ? "Moderate signal" : band === "low" ? "Early signal" : "—";
}

const SIGNAL_WORD: Record<string, string> = {
  search_interest: "search interest",
  social_discussion: "social posts",
  video_attention: "video views",
};
const signalWord = (family: string) => SIGNAL_WORD[family] ?? family.replace(/_/g, " ");
const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

const MONTH = new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
const compact = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });

/** Latest value of the first series whose metric name ends with `suffix` (snapshot counts). */
function latest(series: Series[], suffix: string): number | null {
  const s = series.find((x) => x.metric_name.endsWith(suffix));
  if (!s) return null;
  const p = [...s.points].sort((a, b) => Date.parse(b.measured_at) - Date.parse(a.measured_at))[0];
  return p?.value ?? null;
}

// Tags that name platforms, providers, APIs or metrics anywhere in the tag (#ApifyAPI, #GoogleTrendsAPI,
// #Instagram_Posts_Count), plus generic reach tags: never shown (D-016).
const PROVIDER_IN_TAG = /apify|google|tiktok|instagram|api$|^#api|_(count|sum|total|index)$/;
const REACH_TAG = /^#(trends|insta|ig|reels?|fyp|foryou|foryoupage|viral|explore|trending)$/;
const BLOCKED = (tag: string) => PROVIDER_IN_TAG.test(tag) || REACH_TAG.test(tag);

/** The most common fashion hashtags across recent posts, most frequent first; provenance tags excluded. */
export function topHashtags(texts: (string | null)[], limit = 5): string[] {
  const counts = new Map<string, number>();
  for (const t of texts) {
    const seen = new Set((t ?? "").toLowerCase().match(/#[\p{L}\p{N}_]{3,}/gu) ?? []);
    for (const tag of seen) if (!BLOCKED(tag)) counts.set(tag, (counts.get(tag) ?? 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, limit)
    .map(([tag]) => tag);
}

type SummaryInput = {
  name: string;
  scores: ScoreSet | null;
  /** null when the observations read failed: then nothing is claimed about what was or wasn't collected. */
  series: Series[] | null;
  postTexts: (string | null)[];
};

/** "In the latest scan, …" from the newest social and video counts, or null when there are none. */
function socialLine(series: Series[]): string | null {
  const posts = latest(series, "posts_count");
  const videos = latest(series, "videos_count");
  const views = latest(series, "plays_sum");
  const parts = [
    posts ? `${compact.format(posts)} recent social posts` : null,
    videos ? `${compact.format(videos)} videos` : null,
  ].filter(Boolean);
  if (!parts.length) return null;
  let line = `In the latest scan, ${parts.join(" and ")} mentioned it`;
  if (views) line += `, with about ${compact.format(views)} video views`;
  return line + ".";
}

/** "Why it's trending": short paragraphs built only from what was collected; it never guesses. */
export function buildSummary({ name, scores, series, postTexts }: SummaryInput): string[] {
  const out: string[] = [];
  const loaded = series !== null;
  const all = series ?? [];
  // Only real values count as history; null rows are a refresh that returned nothing.
  const searchTimes = all
    .filter((s) => s.signal_family === "search_interest")
    .flatMap((s) => s.points.filter((p) => p.value !== null).map((p) => Date.parse(p.measured_at)))
    .sort((a, b) => a - b);
  const social = socialLine(all);
  const tags = topHashtags(postTexts);

  if (!scores || scores.label === "insufficient_data" || scores.change_14d === null) {
    out.push(`There isn't enough recent data to call a direction for ${name} yet.`);
    if (searchTimes.length) {
      out.push(
        `Search history goes back to ${MONTH.format(searchTimes[0])}, but there isn't enough recent search data to compare the last two weeks with the two before.`,
      );
    } else if (loaded) {
      out.push("No search history has been collected for it yet.");
    }
    if (social) out.push(social);
    if (tags.length) out.push(`Posts keep coming back to ${tags.join(", ")}.`);
    return out;
  }

  const change = Math.round(scores.change_14d * 10) / 10;
  const dir = change > 0 ? `up ${change}%` : change < 0 ? `down ${Math.abs(change)}%` : "flat";
  let lead = `${name} is ${labelWord(scores.label).toLowerCase()}: searches are ${dir} over the last two weeks compared with the two weeks before.`;
  if (scores.seasonal_context === "seasonal") lead += " That's in line with the usual pattern for this time of year.";
  if (scores.seasonal_context === "unusual") lead += " That's unusual for this time of year.";
  out.push(lead);
  if (social) out.push(social);
  if (tags.length) out.push(`Posts keep coming back to ${tags.join(", ")}.`);
  if (scores.missing_signals.length) {
    out.push(
      `${capital(scores.missing_signals.map(signalWord).join(" and "))} aren't counted in the score yet; they will be once there are enough scans to compare.`,
    );
  }
  if (scores.confidence_band === "low") out.push("Treat this as an early signal: there isn't much data behind it yet.");
  return out;
}

/**
 * Search series on the 0–100 display scale (BE-011): when a series carries `display_index`, every point
 * uses it, and points without one become gaps, so raw alias sums and averages are never mixed.
 */
export function onDisplayScale(series: Series[]): Series[] {
  return series.map((s) =>
    s.signal_family === "search_interest" && s.points.some((p) => p.display_index != null)
      ? { ...s, points: s.points.map((p) => ({ ...p, value: p.display_index ?? null })) }
      : s,
  );
}

/** True when a search series carries the 0–100 `display_index` (BE-011). */
export const isDisplayScale = (s: Series) => s.points.some((p) => p.display_index != null);

/**
 * Chart axis for a search series. Display-scale data gets a hard 0–100 axis (overflow never widens it);
 * raw alias sums keep an automatic axis and say so, rather than clipping real values.
 */
export function searchAxis(display: boolean) {
  return display
    ? { domain: [0, 100] as [number, number], allowDataOverflow: true, caption: "Google search interest, 0–100 (Google Trends; averaged across the names we search for it)" }
    : { domain: [0, "auto"] as [number, "auto"], allowDataOverflow: false, caption: "Google search interest (Google Trends; summed across the names we search for it, so it can exceed 100)" };
}

/** How many real (non-null) search readings exist across all search series. */
export const searchReadings = (series: Series[]) =>
  series.filter((s) => s.signal_family === "search_interest").flatMap((s) => s.points).filter((p) => p.value !== null).length;

/** Board order: scored rows first, by momentum; rows without a score last. */
export function rankBoard(rows: TrendRow[]): TrendRow[] {
  const scored = (r: TrendRow) => r.scores.label !== "insufficient_data";
  return [...rows].sort(
    (a, b) => Number(scored(b)) - Number(scored(a)) || (b.scores.velocity ?? -1) - (a.scores.velocity ?? -1),
  );
}

/** The search series to chart: the one with the most recent real value (Google Trends rescales each request). */
export function pickSearchSeries(series: Series[]): Series | null {
  // Only series with at least two real values; a refresh that returned nothing must not blank the chart.
  const valued = (s: Series) => s.points.filter((p) => p.value !== null);
  const candidates = series.filter((s) => s.signal_family === "search_interest" && valued(s).length >= 2);
  const last = (s: Series) => Math.max(...valued(s).map((p) => Date.parse(p.measured_at)));
  return candidates.sort((a, b) => last(b) - last(a))[0] ?? null;
}

export const RANGES = [
  { key: "2w", label: "2W", days: 14 },
  { key: "1m", label: "1M", days: 31 },
  { key: "3m", label: "3M", days: 92 },
  { key: "1y", label: "1Y", days: 366 },
  { key: "all", label: "All", days: Infinity },
] as const;

/** Points within `days` of the series' latest point. */
export function inRange<T extends { t: number }>(rows: T[], days: number): T[] {
  if (!rows.length || days === Infinity) return rows;
  const end = Math.max(...rows.map((r) => r.t));
  return rows.filter((r) => r.t >= end - days * 86_400_000);
}

/**
 * Trim a series' chart rows to its first and last real value (internal gaps stay as breaks), returning
 * null when fewer than two values can be plotted. Coverage and range anchors use these edges.
 */
export function plottable<R extends { t: number }>(rows: R[], key: string): { rows: R[]; start: number; end: number } | null {
  const has = (r: R) => (r as Record<string, unknown>)[key] != null;
  const first = rows.findIndex(has);
  const last = rows.length - 1 - [...rows].reverse().findIndex(has);
  if (first === -1 || rows.filter(has).length < 2) return null;
  const kept = rows.slice(first, last + 1);
  return { rows: kept, start: kept[0].t, end: kept[kept.length - 1].t };
}

/** One chartable search series: its rows, the row key, its scale and its time span. */
export type ChartOption = { rows: { t: number }[]; dataKey: string; display: boolean; start: number; end: number };

/**
 * The series to draw for a range. Searches are rescaled per request, so series are never merged:
 * each range uses the most recent series that spans it (within 10%), and otherwise the longest one.
 * "All" always uses the longest history.
 */
export function pickForRange<T extends ChartOption>(options: T[], days: number): T | null {
  if (!options.length) return null;
  const span = (o: T) => o.end - o.start;
  const longest = [...options].sort((a, b) => span(b) - span(a) || b.end - a.end)[0];
  if (days === Infinity) return longest;
  const covering = options.filter((o) => span(o) >= days * 86_400_000 * 0.9);
  return covering.sort((a, b) => b.end - a.end || a.rows.length - b.rows.length)[0] ?? longest;
}
