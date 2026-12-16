import type { components } from "./api/schema";
import { age, humanize } from "./format";

export type TrendRow = components["schemas"]["TrendRow"];
export type ScoreSet = components["schemas"]["ScoreSet"];
export type Series = components["schemas"]["Series"];
export type EvidenceItem = components["schemas"]["EvidenceItem"];
export type SourceStatus = components["schemas"]["SourceStatus"];
export type Freshness = components["schemas"]["Freshness"];
export type ObservationPoint = components["schemas"]["ObservationPoint"];

export const SORT_KEYS = ["velocity", "acceleration", "popularity", "confidence", "change_7d", "calculated_at"] as const;
export type SortKey = (typeof SORT_KEYS)[number];
export type Sort = SortKey | `-${SortKey}`;

export const LABELS = [
  "emerging",
  "rising",
  "accelerating",
  "stable",
  "cooling",
  "declining",
  "peaking",
  "fading",
  "insufficient_data",
] as const;
export const BANDS = ["high", "medium", "low"] as const;
export const SIGNALS = ["search_interest", "social_discussion", "video_attention"] as const;

type Params = { [key: string]: string | string[] | undefined };
const first = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v) || undefined;
const pick = <T extends string>(v: string | undefined, allowed: readonly T[]) =>
  v && (allowed as readonly string[]).includes(v) ? (v as T) : undefined;

/** Index filters and sort, read from the URL; unknown values are dropped, so the default view is shown. */
export function readIndexParams(sp: Params) {
  const rawSort = first(sp.sort);
  const key = pick(rawSort?.replace(/^-/, ""), SORT_KEYS);
  return {
    sort: (key ? (rawSort!.startsWith("-") ? `-${key}` : key) : "-velocity") as Sort,
    type: first(sp.type),
    label: pick(first(sp.label), LABELS),
    band: pick(first(sp.band), BANDS),
    signal: pick(first(sp.signal), SIGNALS),
    cursor: first(sp.cursor),
  };
}
export type IndexParams = ReturnType<typeof readIndexParams>;

export const isFiltered = (p: IndexParams) => Boolean(p.type || p.label || p.band || p.signal);

/** The API query for GET /trends. */
export const trendsQuery = (p: IndexParams) => ({
  sort: p.sort,
  entity_type: p.type ? [p.type] : undefined,
  label: p.label ? [p.label] : undefined,
  confidence_band: p.band ? [p.band] : undefined,
  signal_family: p.signal ? [p.signal] : undefined,
  cursor: p.cursor,
  limit: 50,
});

/** Index URL with the given changes; changing filters or sort resets the cursor. */
export function indexHref(p: IndexParams, change: Partial<IndexParams>): string {
  const next = { ...p, cursor: undefined, ...change };
  const q = new URLSearchParams();
  if (next.sort !== "-velocity") q.set("sort", next.sort);
  if (next.type) q.set("type", next.type);
  if (next.label) q.set("label", next.label);
  if (next.band) q.set("band", next.band);
  if (next.signal) q.set("signal", next.signal);
  if (next.cursor) q.set("cursor", next.cursor);
  const s = q.toString();
  return s ? `/index?${s}` : "/index";
}

/** Retry keeps the failed view: same filters, sort and page. */
export const indexRetryHref = (p: IndexParams) => indexHref(p, { cursor: p.cursor });

/** Dossier URL for an entity and chart period (also its retry target). */
export const dossierHref = (entityId: string, period: string) => `/index/${entityId}?period=${period}`;

/** Clicking a column header sorts descending first, then toggles. */
export function nextSort(current: Sort, key: SortKey): Sort {
  return current === `-${key}` ? key : `-${key}`;
}

export type ChartRow = { t: number } & Record<string, number | null>;
export type ChartLine = { key: string; label: string; unit: string; quality: Record<number, string> };

/**
 * Merge a family's series into rows on a shared time axis. A null value stays null, and a time
 * gap of more than twice a series' usual step inserts a null break, so lines never bridge gaps.
 */
export function toChartRows(series: Series[]): { rows: ChartRow[]; lines: ChartLine[] } {
  const byTime = new Map<number, ChartRow>();
  const lines: ChartLine[] = [];
  series.forEach((s, i) => {
    const key = `s${i}`;
    const geo = s.geography ? ` · ${s.geography}` : "";
    const quality: Record<number, string> = {};
    lines.push({ key, label: `${humanize(s.metric_name)} (${s.source.name}${geo})`, unit: s.unit, quality });
    const pts = [...s.points].sort((a, b) => Date.parse(a.measured_at) - Date.parse(b.measured_at));
    const steps = pts.slice(1).map((p, j) => Date.parse(p.measured_at) - Date.parse(pts[j].measured_at));
    const usual = median(steps);
    pts.forEach((p, j) => {
      const t = Date.parse(p.measured_at);
      if (j > 0 && usual > 0 && t - Date.parse(pts[j - 1].measured_at) > 2 * usual) {
        const gapAt = Date.parse(pts[j - 1].measured_at) + usual;
        row(byTime, gapAt)[key] = null;
      }
      row(byTime, t)[key] = p.value;
      quality[t] = p.quality_status;
    });
  });
  const rows = [...byTime.values()].sort((a, b) => a.t - b.t);
  return { rows, lines };
}

function row(map: Map<number, ChartRow>, t: number): ChartRow {
  let r = map.get(t);
  if (!r) map.set(t, (r = { t } as ChartRow));
  return r;
}

function median(xs: number[]): number {
  if (!xs.length) return 0;
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.floor(s.length / 2)];
}

/** Group series by signal family, in a stable display order. */
export function byFamily(series: Series[]): [string, Series[]][] {
  const groups = new Map<string, Series[]>();
  for (const s of series) groups.set(s.signal_family, [...(groups.get(s.signal_family) ?? []), s]);
  const order = (f: string) => {
    const i = (SIGNALS as readonly string[]).indexOf(f);
    return i === -1 ? SIGNALS.length : i;
  };
  return [...groups.entries()].sort((a, b) => order(a[0]) - order(b[0]) || a[0].localeCompare(b[0]));
}

/** Series with two or more measured points get a chart; the rest are shown as their latest value. */
export function splitSeries(series: Series[]): { charted: Series[]; snapshots: Series[] } {
  const measured = (s: Series) => s.points.filter((p) => p.value !== null).length;
  return { charted: series.filter((s) => measured(s) >= 2), snapshots: series.filter((s) => measured(s) < 2) };
}

/** The latest point of a series (by measured time), or null when it has none. */
export function latestPoint(s: Series) {
  return [...s.points].sort((a, b) => Date.parse(b.measured_at) - Date.parse(a.measured_at))[0] ?? null;
}

/** `stale` is null when freshness is unknown because source cadences could not be loaded. */
export type PointStatus = { quality: string; partial: boolean; stale: boolean | null; age: string };

/** Expected cadence (hours) per source id; null when the sources read failed, so staleness is unknown. */
export type Cadence = Record<string, number | null> | null;

/**
 * Quality and staleness of one observation (FRONTEND_DESIGN_SYSTEM.md §7): anything not `measured` is
 * flagged, and a point collected longer ago than its source's expected cadence is stale, whatever its value.
 */
export function pointStatus(
  p: ObservationPoint,
  cadenceHours: number | null | undefined,
  now: Date = new Date(),
  cadenceKnown = true,
): PointStatus {
  const hours = (now.getTime() - Date.parse(p.collected_at)) / 3_600_000;
  return {
    quality: p.quality_status,
    partial: p.quality_status !== "measured",
    stale: !cadenceKnown ? null : typeof cadenceHours === "number" && hours > cadenceHours,
    age: age(p.collected_at, now),
  };
}
