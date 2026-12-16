import { humanize, shortDate } from "@/lib/format";
import type { EvidenceItem, ScoreSet } from "@/lib/trends";

/** Evidence (drivers) behind a score, like related news on a stock page (D-013). */
export function EvidenceList({ items, limit }: { items: EvidenceItem[]; limit?: number }) {
  const shown = limit ? items.slice(0, limit) : items;
  return (
    <ol className="divide-y divide-rule">
      {shown.map((e, i) => (
        <li key={`${e.source.id}-${e.collected_at}-${i}`} className="py-3">
          <p className="label text-ink-muted">
            <span className="num">{shortDate(e.published_at ?? e.collected_at)}</span>
            {e.published_at ? "" : " · collected"} · {e.source.name}
          </p>
          {e.title ? <p className="font-medium">{e.title}</p> : null}
          {e.excerpt_withheld ? (
            <p className="text-sm text-ink-muted italic">Excerpt withheld under the source&apos;s retention policy.</p>
          ) : e.excerpt ? (
            <p className="text-sm line-clamp-3">{e.excerpt}</p>
          ) : null}
          {e.url ? (
            <a href={e.url} target="_blank" rel="noopener noreferrer" className="label text-accent hover:underline">
              Open source<span className="sr-only"> (opens in a new tab)</span> →
            </a>
          ) : (
            <span className="label text-ink-muted">Link unavailable</span>
          )}
        </li>
      ))}
    </ol>
  );
}

type Components = Record<string, unknown>;
const num = (v: unknown) => (typeof v === "number" ? v : null);

/** What went into the score: weights, missing families and their reasons, and the version. */
export function MethodNote({ scores, components }: { scores: ScoreSet | null; components: Components }) {
  if (!scores) return <p className="text-sm text-ink-muted">No score has been calculated yet.</p>;
  const weights = (components.weights ?? {}) as Record<string, unknown>;
  const popularityReason = typeof components.popularity_reason === "string" ? components.popularity_reason : null;
  return (
    <dl className="space-y-3 text-sm">
      <div>
        <dt className="label text-ink-muted">Included</dt>
        <dd>
          {Object.keys(weights).length
            ? Object.entries(weights)
                .map(([k, w]) => `${humanize(k)} (weight ${num(w)?.toFixed(2) ?? "—"})`)
                .join(", ")
            : "—"}
        </dd>
      </div>
      <div>
        <dt className="label text-ink-muted">Missing</dt>
        <dd>
          {scores.missing_signals.length
            ? scores.missing_signals.map(humanize).join(", ") + ": not counted in this score"
            : "Nothing missing"}
        </dd>
      </div>
      {popularityReason ? (
        <div>
          <dt className="label text-ink-muted">Popularity</dt>
          <dd>Not scored: {humanize(popularityReason).toLowerCase()}.</dd>
        </div>
      ) : null}
      {scores.seasonal_context ? (
        <div>
          <dt className="label text-ink-muted">Season</dt>
          <dd>
            {scores.seasonal_context === "seasonal"
              ? "Movement is in line with the same time last year."
              : "Movement is unusual for the time of year."}
          </dd>
        </div>
      ) : null}
      <div>
        <dt className="label text-ink-muted">Window and version</dt>
        <dd className="num text-xs">
          {shortDate(scores.window_start)} – {shortDate(scores.window_end)} · score {scores.score_version}
        </dd>
      </div>
    </dl>
  );
}
