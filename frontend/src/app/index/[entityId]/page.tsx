import Link from "next/link";
import { io } from "next/cache";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { dateTime, daysAgo } from "@/lib/format";
import { typeLabel } from "@/lib/taxonomy";
import { byFamily, dossierHref } from "@/lib/trends";
import { EvidenceList, MethodNote } from "@/components/Evidence";
import { FamilySignals } from "@/components/FamilySignals";
import { EmptyState, ErrorState, LoadingRows } from "@/components/States";
import { FreshnessTag, ScoreCluster } from "@/components/TrendBits";

type Props = {
  params: Promise<{ entityId: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
};
const PERIODS = ["7d", "30d", "90d"] as const;
type Period = (typeof PERIODS)[number];
const DAYS: Record<Period, number> = { "7d": 7, "30d": 30, "90d": 90 };

export default function DossierPage(props: Props) {
  return (
    <div className="space-y-8">
      <p className="label text-ink-muted">
        <Link href="/index" className="hover:underline">
          Index
        </Link>{" "}
        / Dossier
      </p>
      <Suspense fallback={<LoadingRows rows={8} />}>
        <Dossier {...props} />
      </Suspense>
    </div>
  );
}

// Uncached per-request reads: trend detail, observations for the period, and evidence.
async function Dossier({ params, searchParams }: Props) {
  await io();
  const { entityId } = await params;
  const raw = (await searchParams).period;
  const period: Period = PERIODS.find((p) => p === raw) ?? "90d";
  const from = daysAgo(DAYS[period]);
  const path = { entity_id: entityId };

  const [trend, obs, evidence, sources] = await Promise.all([
    read(api.GET("/api/v1/trends/{entity_id}", { params: { path, query: { period } } })),
    read(api.GET("/api/v1/entities/{id}/observations", { params: { path: { id: entityId }, query: { from } } })),
    read(api.GET("/api/v1/trends/{entity_id}/evidence", { params: { path, query: { limit: 20 } } })),
    read(api.GET("/api/v1/sources")),
  ]);
  // Expected cadence per source, so stale observations are flagged even when the score itself is fresh.
  const cadence = Object.fromEntries(
    (sources.ok ? sources.data.items : []).map((s) => [s.id, s.freshness.expected_cadence_hours ?? null]),
  );
  const here = dossierHref(entityId, period);
  if (!trend.ok && (trend.status === 404 || trend.status === 422)) notFound(); // unknown or malformed id
  if (!trend.ok) return <ErrorState message={trend.message} retryHref={here} />;

  const t = trend.data;
  const popularityReason = typeof t.components.popularity_reason === "string" ? t.components.popularity_reason : undefined;
  return (
    <article className="space-y-10">
      <header className="space-y-4 border-b-2 border-ink pb-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-5xl leading-none">{t.entity.canonical_name}</h1>
            <p className="label mt-2 text-ink-muted">
              {typeLabel(t.entity.entity_type)}
              {t.entity.parent ? (
                <>
                  {" · "}
                  <Link href={`/catalog/${t.entity.parent.id}`} className="hover:underline">
                    {t.entity.parent.canonical_name}
                  </Link>
                </>
              ) : null}
              {" · "}
              <Link href={`/catalog/${t.entity.id}`} className="hover:underline">
                Catalog profile
              </Link>
            </p>
          </div>
          <div className="text-right">
            <FreshnessTag freshness={t.freshness} />
            {t.current ? (
              <p className="num text-xs text-ink-muted">
                {t.current.score_version} · {dateTime(t.current.calculated_at)}
              </p>
            ) : null}
          </div>
        </div>
        <ScoreCluster scores={t.current} popularityReason={popularityReason} />
      </header>

      <div className="grid gap-10 md:grid-cols-[2fr_1fr]">
        <section aria-labelledby="summary">
          <h2 id="summary" className="label mb-2">
            Summary
          </h2>
          <p className="font-display text-2xl leading-snug">
            {t.explanation_summary ?? "No explanation yet: this entity has not been scored."}
          </p>
        </section>
        <section aria-labelledby="method">
          <h2 id="method" className="label mb-2">
            Method
          </h2>
          <MethodNote scores={t.current} components={t.components} />
        </section>
      </div>

      <section aria-labelledby="signals" className="space-y-4">
        <div className="flex items-baseline justify-between">
          <h2 id="signals" className="label">
            Signals
          </h2>
          <nav aria-label="Chart period" className="flex gap-4">
            {PERIODS.map((p) => (
              <Link
                key={p}
                href={dossierHref(entityId, p)}
                aria-current={p === period ? "page" : undefined}
                className={`label ${p === period ? "underline" : "text-ink-muted hover:text-ink"}`}
              >
                {p}
              </Link>
            ))}
          </nav>
        </div>
        {!obs.ok ? (
          <ErrorState message={obs.message} retryHref={here} />
        ) : obs.data.series.every((s) => s.points.length === 0) ? (
          <EmptyState reason="no_data" hint="No observations collected yet for this period." />
        ) : (
          <div className="space-y-8">
            {byFamily(obs.data.series.filter((s) => s.points.length)).map(([family, series]) => (
              <FamilySignals key={family} family={family} series={series} cadence={cadence} />
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-10 md:grid-cols-[2fr_1fr]">
        <section aria-labelledby="evidence">
          <h2 id="evidence" className="label mb-2">
            Evidence
          </h2>
          {!evidence.ok ? (
            <ErrorState message={evidence.message} retryHref={here} />
          ) : evidence.data.items.length === 0 ? (
            <EmptyState reason="no_data" hint="No posts or rising searches are linked to the current score." />
          ) : (
            <EvidenceList items={evidence.data.items} />
          )}
        </section>
        <section aria-labelledby="related">
          <h2 id="related" className="label mb-2">
            Related
          </h2>
          {t.related.length ? (
            <ul className="space-y-1">
              {t.related.map((r) => (
                <li key={r.id}>
                  <Link href={`/index/${r.id}`} className="hover:text-accent hover:underline">
                    {r.canonical_name}
                  </Link>{" "}
                  <span className="label text-ink-muted">{typeLabel(r.entity_type)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-ink-muted">No related entities recorded.</p>
          )}
        </section>
      </div>
    </article>
  );
}
