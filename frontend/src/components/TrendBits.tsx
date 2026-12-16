import { age, humanize, showChange, showNumber, type Shown } from "@/lib/format";
import type { Freshness, ScoreSet } from "@/lib/trends";

// A formatted value; missing values carry their reason for hover, focus and screen readers (§7).
export function Num({ shown, className = "" }: { shown: Shown; className?: string }) {
  if (shown.missing) {
    return (
      <span className={`num text-ink-muted ${className}`} title={shown.reason} tabIndex={0}>
        —<span className="sr-only">{shown.reason}</span>
      </span>
    );
  }
  const tone = shown.text.startsWith("▲") ? "text-ink" : shown.text.startsWith("▼") ? "text-accent" : "";
  return <span className={`num ${tone} ${className}`}>{shown.text}</span>;
}

export const Score = ({ value, reason }: { value: number | null; reason?: string | null }) => (
  <Num shown={showNumber(value, reason)} />
);
export const Change = ({ value }: { value: number | null }) => <Num shown={showChange(value)} />;

// Label words carry meaning on their own; colour is never the only signal.
export function LabelTag({ label }: { label: ScoreSet["label"] }) {
  const strong = ["accelerating", "rising", "emerging"].includes(label);
  const weak = label === "insufficient_data";
  return (
    <span className={`label ${strong ? "text-accent" : weak ? "text-ink-muted" : "text-ink"}`}>
      {weak ? "Insufficient data" : humanize(label)}
    </span>
  );
}

export function ConfidenceTag({ band }: { band: ScoreSet["confidence_band"] }) {
  if (!band) return <Num shown={showNumber(null, "insufficient_data")} />;
  return <span className="label">{band === "medium" ? "Med" : humanize(band)}</span>;
}

// Stale values show the word and their age (§7); fresh values show their age quietly.
export function FreshnessTag({ freshness, now }: { freshness: Freshness; now?: Date }) {
  const at = freshness.last_collected_at;
  if (!at) return <span className="label text-ink-muted">Never collected</span>;
  if (freshness.is_stale) {
    return (
      <span className="label text-stale">
        <span aria-hidden="true">◐ </span>Stale · {age(at, now)}
      </span>
    );
  }
  return <span className="label text-ink-muted">{age(at, now)} ago</span>;
}

/** POP · VEL · ACC · CONF · label, as on the Dossier header. */
export function ScoreCluster({ scores, popularityReason }: { scores: ScoreSet | null; popularityReason?: string }) {
  if (!scores) {
    return <p className="label text-ink-muted">No score yet: nothing has been calculated for this entity.</p>;
  }
  const items: [string, React.ReactNode][] = [
    ["Pop", <Score key="p" value={scores.popularity} reason={popularityReason} />],
    ["Vel", <Score key="v" value={scores.velocity} />],
    ["Acc", <Score key="a" value={scores.acceleration} />],
    ["Conf", <ConfidenceTag key="c" band={scores.confidence_band} />],
    ["14d", <Change key="d" value={scores.change_14d} />],
  ];
  return (
    <dl className="flex flex-wrap items-baseline gap-x-6 gap-y-2">
      {items.map(([k, v]) => (
        <div key={k} className="flex items-baseline gap-2">
          <dt className="label text-ink-muted">{k}</dt>
          <dd className="text-xl">{v}</dd>
        </div>
      ))}
      <div>
        <dt className="sr-only">Label</dt>
        <dd>
          <LabelTag label={scores.label} />
        </dd>
      </div>
    </dl>
  );
}
