// Numeric and time display rules (FRONTEND_DESIGN_SYSTEM.md §7): null is never shown as 0.

export type Shown = { text: string; missing: boolean; reason?: string };

const MISSING_REASON: Record<string, string> = {
  insufficient_data: "Insufficient data",
  insufficient_peers: "Not enough comparable entities yet",
  unknown: "Unknown value",
  unavailable: "Unavailable",
};

export const reasonText = (code: string | null | undefined) =>
  (code && MISSING_REASON[code]) ?? "Insufficient data";

/** A score or measured value, rounded; null becomes a dash with a reason. */
export function showNumber(value: number | null | undefined, reason?: string | null, digits = 0): Shown {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return { text: "—", missing: true, reason: reasonText(reason) };
  }
  return { text: value.toFixed(digits), missing: false };
}

/** A percentage change with its sign and direction marker: ▲ up, ▼ down. */
export function showChange(value: number | null | undefined, reason?: string | null): Shown {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return { text: "—", missing: true, reason: reasonText(reason ?? "insufficient_data") };
  }
  const rounded = Math.round(value * 10) / 10;
  if (rounded === 0) return { text: "0.0%", missing: false };
  return { text: `${rounded > 0 ? "▲+" : "▼−"}${Math.abs(rounded).toFixed(1)}%`, missing: false }; // arrow and sign (D-016)
}

/** Large counts in compact form (2.2M, 89.6K), for chart axes and evidence. */
export function compact(value: number): string {
  return new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(value);
}

/** ISO timestamp for the start of a trailing window of `days` days. */
export const daysAgo = (days: number, now: Date = new Date()) =>
  new Date(now.getTime() - days * 86_400_000).toISOString();

/** Age of a timestamp in the largest whole unit ("30h", "4d"), relative to now. */
export function age(iso: string, now: Date = new Date()): string {
  const hours = Math.max(0, (now.getTime() - new Date(iso).getTime()) / 3_600_000);
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))}m`;
  if (hours < 48) return `${Math.round(hours)}h`;
  return `${Math.round(hours / 24)}d`;
}

const DATE = new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" });
const DATETIME = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "UTC",
  hour12: false,
});

export const shortDate = (iso: string) => DATE.format(new Date(iso)).toUpperCase();
export const dateTime = (iso: string) => `${DATETIME.format(new Date(iso)).toUpperCase()} UTC`;

/** Human label for score labels, families and enum-like codes ("social_discussion" -> "Social discussion"). */
export function humanize(code: string): string {
  const s = code.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}
