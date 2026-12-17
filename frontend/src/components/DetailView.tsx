import Link from "next/link";
import type { components } from "@/lib/api/schema";
import { humanize } from "@/lib/format";
import type { Read } from "@/lib/pages";
import { typeLabel } from "@/lib/taxonomy";
import { toChartRows } from "@/lib/trends";
import { buildSummary, confidenceWord, isDisplayScale, labelTone, onDisplayScale, plottable, searchReadings } from "@/lib/words";
import { SearchChart, type SearchOption } from "./SearchChart";
import { ErrorState } from "./States";
import { Change, DataAge, Momentum, Status } from "./TrendBits";

type Props = {
  trend: components["schemas"]["TrendDetail"];
  obs: Read<components["schemas"]["Observations"]>;
  posts: Read<components["schemas"]["Evidence"]>;
  retryHref: string;
};

/** The detail page from its reads; a failed observations or posts read keeps the rest and offers a retry. */
export function DetailView({ trend: t, obs, posts, retryHref }: Props) {
  const series = obs.ok ? onDisplayScale(obs.data.series) : null;
  const summary = buildSummary({
    name: t.entity.canonical_name,
    scores: t.current,
    series,
    postTexts: posts.ok ? posts.data.items.map((p) => [p.title, p.excerpt].filter(Boolean).join(" ")) : [],
  });
  // Every search series with at least two real readings can be charted; the range picks among them.
  const options: SearchOption[] = (series ?? [])
    .filter((s) => s.signal_family === "search_interest" && s.points.filter((p) => p.value !== null).length >= 2)
    .flatMap((s) => {
      const { rows, lines } = toChartRows([s]);
      const p = plottable(rows, lines[0].key); // edges are the first and last real values
      return p ? [{ rows: p.rows, dataKey: lines[0].key, display: isDisplayScale(s), start: p.start, end: p.end }] : [];
    });
  const tone = t.current ? labelTone(t.current.label) : "flat";

  return (
    <article className="space-y-10">
      <header className="space-y-5 border-b-2 border-ink pb-6">
        <div>
          <h1 className="font-display text-6xl leading-none">{t.entity.canonical_name}</h1>
          <p className="mt-2 text-sm text-ink-muted">
            {humanize(typeLabel(t.entity.entity_type))}
            {t.entity.parent ? ` · ${t.entity.parent.canonical_name}` : ""}
          </p>
        </div>
        {t.current ? (
          <dl className="flex flex-wrap items-end gap-x-10 gap-y-4">
            <div>
              <dt className="label text-ink-muted">2-week change</dt>
              <dd className="text-4xl">
                <Change value={t.current.change_14d} />
              </dd>
            </div>
            <div>
              <dt className="label text-ink-muted">Trend</dt>
              <dd className="text-lg">
                <Status label={t.current.label} />
              </dd>
            </div>
            <div>
              <dt className="label text-ink-muted">Momentum</dt>
              <dd>
                <Momentum value={t.current.velocity} />
              </dd>
            </div>
            <div>
              <dt className="label text-ink-muted">Confidence</dt>
              <dd>{confidenceWord(t.current.confidence_band)}</dd>
            </div>
            <div className="ml-auto">
              <DataAge freshness={t.freshness} />
            </div>
          </dl>
        ) : (
          <p className="text-sm text-ink-muted">Not scored yet.</p>
        )}
      </header>

      <section aria-labelledby="why" className="max-w-3xl space-y-3">
        <h2 id="why" className="label">
          Why it&apos;s trending
        </h2>
        {summary.map((p, i) => (
          <p key={i} className={i === 0 ? "font-display text-2xl leading-snug" : "leading-relaxed"}>
            {p}
          </p>
        ))}
        {!posts.ok ? (
          <ErrorState message={`Recent posts couldn't be loaded, so post themes are missing (${posts.message}).`} retryHref={retryHref} />
        ) : null}
      </section>

      <section aria-labelledby="history" className="space-y-3">
        <h2 id="history" className="label">
          Search history
        </h2>
        {!obs.ok ? (
          <ErrorState message={obs.message} retryHref={retryHref} />
        ) : options.length ? (
          <SearchChart options={options} rising={tone === "flat" ? null : tone === "up"} />
        ) : (
          <p className="text-sm text-ink-muted">
            {searchReadings(series ?? []) === 0
              ? "No search history collected yet."
              : "Not enough comparable search readings yet: the chart needs at least two from the same search."}
          </p>
        )}
      </section>

      {t.related.length ? (
        <section aria-labelledby="related" className="space-y-2">
          <h2 id="related" className="label">
            Related
          </h2>
          <ul className="flex flex-wrap gap-x-6 gap-y-1">
            {t.related.map((r) => (
              <li key={r.id}>
                <Link href={`/index/${r.id}`} className="hover:text-accent hover:underline">
                  {r.canonical_name}
                </Link>{" "}
                <span className="text-xs text-ink-muted">{humanize(typeLabel(r.entity_type))}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </article>
  );
}
