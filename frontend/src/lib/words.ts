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

/** The most common hashtags across recent posts, most frequent first. */
export function topHashtags(texts: (string | null)[], limit = 5): string[] {
  const counts = new Map<string, number>();
  for (const t of texts) {
    const seen = new Set((t ?? "").toLowerCase().match(/#[\p{L}\p{N}_]{3,}/gu) ?? []);
    for (const tag of seen) counts.set(tag, (counts.get(tag) ?? 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, limit)
    .map(([tag]) => tag);
}

type SummaryInput = {
  name: string;
  scores: ScoreSet | null;
  series: Series[];
  postTexts: (string | null)[];
};

/** "Why it's trending": short paragraphs built only from what was collected; it never guesses. */
export function buildSummary({ name, scores, series, postTexts }: SummaryInput): string[] {
  const out: string[] = [];
  const search = series.filter((s) => s.signal_family === "search_interest" && s.points.length);
  const firstSearch = search
    .flatMap((s) => s.points)
    .map((p) => Date.parse(p.measured_at))
    .sort((a, b) => a - b)[0];

  if (!scores || scores.label === "insufficient_data" || scores.change_14d === null) {
    out.push(`There isn't enough recent data to call a direction for ${name} yet.`);
    if (firstSearch) {
      out.push(
        `Search history goes back to ${MONTH.format(firstSearch)}, but the last few weeks are incomplete, so the two-week comparison can't be made. It will update after the next collection.`,
      );
    } else {
      out.push("Nothing has been collected for it yet.");
    }
    return out;
  }

  const change = Math.round(scores.change_14d * 10) / 10;
  const dir = change > 0 ? `up ${change}%` : change < 0 ? `down ${Math.abs(change)}%` : "flat";
  let lead = `${name} is ${labelWord(scores.label).toLowerCase()}: searches are ${dir} over the last two weeks compared with the two weeks before.`;
  if (scores.seasonal_context === "seasonal") lead += " That's in line with the usual pattern for this time of year.";
  if (scores.seasonal_context === "unusual") lead += " That's unusual for this time of year.";
  out.push(lead);

  const posts = latest(series, "posts_count");
  const videos = latest(series, "videos_count");
  const views = latest(series, "plays_sum");
  const parts = [
    posts ? `${compact.format(posts)} recent social posts` : null,
    videos ? `${compact.format(videos)} videos` : null,
  ].filter(Boolean);
  if (parts.length) {
    let social = `In the latest scan, ${parts.join(" and ")} mentioned it`;
    if (views) social += `, with about ${compact.format(views)} video views`;
    out.push(social + ".");
  }
  const tags = topHashtags(postTexts);
  if (tags.length) out.push(`Posts keep coming back to ${tags.join(", ")}.`);

  if (scores.missing_signals.length) {
    out.push(
      `${capital(scores.missing_signals.map(signalWord).join(" and "))} aren't counted in the score yet; they will be once there are enough scans to compare.`,
    );
  }
  if (scores.confidence_band === "low") out.push("Treat this as an early signal: there isn't much data behind it yet.");
  return out;
}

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
