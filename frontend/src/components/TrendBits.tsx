import { age, showChange, showNumber, type Shown } from "@/lib/format";
import type { Freshness, ScoreSet } from "@/lib/trends";
import { labelTone, labelWord } from "@/lib/words";

const TONE = { up: "text-up", down: "text-down", flat: "text-ink" } as const;

// A formatted value; missing values carry their reason for hover, focus and screen readers (§7).
export function Num({ shown, className = "" }: { shown: Shown; className?: string }) {
  if (shown.missing) {
    return (
      <span className={`num text-ink-muted ${className}`} title={shown.reason} tabIndex={0}>
        —<span className="sr-only">{shown.reason}</span>
      </span>
    );
  }
  const tone = shown.text.startsWith("▲") ? TONE.up : shown.text.startsWith("▼") ? TONE.down : "";
  return <span className={`num ${tone} ${className}`}>{shown.text}</span>;
}

/** Two-week change, green for up and red for down, always with ▲/▼. */
export const Change = ({ value, className }: { value: number | null; className?: string }) => (
  <Num shown={showChange(value, "insufficient_data")} className={className} />
);

/** Trend status in words ("Rising", "Holding steady"), coloured by direction. */
export function Status({ label }: { label: ScoreSet["label"] }) {
  const tone = labelTone(label);
  return <span className={`label ${label === "insufficient_data" ? "text-ink-muted" : TONE[tone]}`}>{labelWord(label)}</span>;
}

/** Momentum 0–100 as a number and a bar; the bar is decorative, the number carries the value. */
export function Momentum({ value }: { value: number | null }) {
  const shown = showNumber(value, "insufficient_data");
  return (
    <span className="inline-flex items-center gap-2">
      <Num shown={shown} className="w-7 text-right" />
      <span aria-hidden="true" className="h-1.5 w-16 bg-rule">
        {value !== null ? <span className="block h-full bg-ink" style={{ width: `${Math.max(2, Math.min(100, value))}%` }} /> : null}
      </span>
    </span>
  );
}

/** How old the underlying data is, in words; flagged when it is older than expected. */
export function DataAge({ freshness, now }: { freshness: Freshness; now?: Date }) {
  const at = freshness.last_collected_at;
  if (!at) return <span className="text-xs text-ink-muted">—</span>; // no scored data yet: nothing to date
  return freshness.is_stale ? (
    <span className="text-xs text-stale">
      <span aria-hidden="true">◐ </span>Data {age(at, now)} old
    </span>
  ) : (
    <span className="text-xs text-ink-muted">Updated {age(at, now)} ago</span>
  );
}
