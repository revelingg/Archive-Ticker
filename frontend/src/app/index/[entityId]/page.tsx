import Link from "next/link";
import { io } from "next/cache";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { humanize } from "@/lib/format";
import { typeLabel } from "@/lib/taxonomy";
import { toChartRows } from "@/lib/trends";
import { buildSummary, confidenceWord, labelTone, pickSearchSeries } from "@/lib/words";
import { SearchChart } from "@/components/SearchChart";
import { ErrorState, LoadingRows } from "@/components/States";
import { Change, DataAge, Momentum, Status } from "@/components/TrendBits";

type Props = { params: Promise<{ entityId: string }> };
const FULL_HISTORY = "2000-01-01T00:00:00Z";

export default function DetailPage(props: Props) {
  return (
    <div className="space-y-8">
      <p className="label text-ink-muted">
        <Link href="/" className="hover:underline">
          Board
        </Link>{" "}
        / Detail
      </p>
      <Suspense fallback={<LoadingRows rows={8} />}>
        <Detail {...props} />
      </Suspense>
    </div>
  );
}

// Uncached per-request reads: the trend, its observations and the posts behind it (for themes only).
async function Detail({ params }: Props) {
  await io();
  const { entityId } = await params;
  const path = { entity_id: entityId };
  const [trend, obs, posts] = await Promise.all([
    read(api.GET("/api/v1/trends/{entity_id}", { params: { path } })),
    // Full history: the endpoint's default window is recent only, and the chart offers 1Y and All.
    read(api.GET("/api/v1/entities/{id}/observations", { params: { path: { id: entityId }, query: { from: FULL_HISTORY } } })),
    read(api.GET("/api/v1/trends/{entity_id}/evidence", { params: { path, query: { limit: 50 } } })),
  ]);
  if (!trend.ok && (trend.status === 404 || trend.status === 422)) notFound(); // unknown or malformed id
  if (!trend.ok) return <ErrorState message={trend.message} retryHref={`/index/${entityId}`} />;

  const t = trend.data;
  const series = obs.ok ? obs.data.series : [];
  const summary = buildSummary({
    name: t.entity.canonical_name,
    scores: t.current,
    series,
    postTexts: posts.ok ? posts.data.items.map((p) => [p.title, p.excerpt].filter(Boolean).join(" ")) : [],
  });
  const search = pickSearchSeries(series);
  const chart = search ? toChartRows([search]) : null;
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
      </section>

      <section aria-labelledby="history" className="space-y-3">
        <h2 id="history" className="label">
          Search history
        </h2>
        {!obs.ok ? (
          <ErrorState message={obs.message} retryHref={`/index/${entityId}`} />
        ) : chart && chart.rows.length > 1 ? (
          <SearchChart rows={chart.rows} dataKey={chart.lines[0].key} rising={tone === "flat" ? null : tone === "up"} />
        ) : (
          <p className="text-sm text-ink-muted">No search history collected yet.</p>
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
