import Link from "next/link";
import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { dateTime, humanize } from "@/lib/format";
import type { components } from "@/lib/api/schema";
import type { TrendRow } from "@/lib/trends";
import { EvidenceList } from "@/components/Evidence";
import { HealthTag } from "@/components/SourceTable";
import { EmptyState, ErrorState, LoadingRows } from "@/components/States";
import { TrendTable } from "@/components/TrendTable";
import { Change, ConfidenceTag, FreshnessTag, LabelTag, Score } from "@/components/TrendBits";

type ReportRow = components["schemas"]["ReportRow"];

export default function BriefingPage() {
  return (
    <div className="space-y-10">
      <header>
        <p className="label text-ink-muted">Briefing</p>
        <h1 className="sr-only">Briefing</h1>
      </header>
      <Suspense fallback={<LoadingRows rows={8} />}>
        <Briefing />
      </Suspense>
    </div>
  );
}

// Uncached per-request reads of the overview and the latest "what's moving now" report.
async function Briefing() {
  await io();
  const [overview, report] = await Promise.all([
    read(api.GET("/api/v1/dashboard/overview")),
    read(api.GET("/api/v1/reports/moving-now")),
  ]);
  if (!overview.ok) return <ErrorState message={overview.message} retryHref="/" />;
  const o = overview.data;

  return (
    <>
      <div className="grid gap-10 border-b-2 border-ink pb-10 lg:grid-cols-[3fr_2fr]">
        <Lead row={o.lead} />
        <section aria-labelledby="accelerated">
          <h2 id="accelerated" className="label mb-3">
            Most accelerated
          </h2>
          {o.most_accelerated.length ? (
            <TrendTable rows={o.most_accelerated} caption="Most accelerated trends" />
          ) : (
            <EmptyState reason="no_data" hint="Acceleration needs at least two scoring cycles." />
          )}
        </section>
      </div>

      <section aria-labelledby="moving" className="space-y-4">
        <div className="flex items-baseline justify-between">
          <h2 id="moving" className="label">
            What&apos;s moving now
          </h2>
          {report.ok && report.data.cycle_end ? (
            <span className="label text-ink-muted">Cycle ending {dateTime(report.data.cycle_end)}</span>
          ) : null}
        </div>
        {!report.ok ? (
          <ErrorState message={report.message} retryHref="/" />
        ) : (
          <div className="grid gap-8 md:grid-cols-3">
            <ReportGroup title="Buy or source" rows={report.data.buy_or_source ?? []} />
            <ReportGroup title="Watch" rows={report.data.watch ?? []} />
            <ReportGroup title="Peaking or fading" rows={report.data.peaking_or_fading ?? []} />
          </div>
        )}
      </section>

      <section aria-labelledby="sources" className="border-t border-rule pt-4">
        <h2 id="sources" className="label mb-2">
          <Link href="/sources" className="hover:underline">
            Sources
          </Link>
        </h2>
        <ul className="flex flex-wrap gap-x-8 gap-y-2">
          {o.sources.map((s) => (
            <li key={s.id} className="flex items-baseline gap-2">
              <span className="text-sm">{s.name}</span>
              <HealthTag health={s.health} />
              {s.freshness.last_collected_at ? <FreshnessTag freshness={s.freshness} /> : null}
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

function Lead({ row }: { row: TrendRow | null }) {
  if (!row) {
    return (
      <section aria-labelledby="lead">
        <h2 id="lead" className="label mb-3">
          Lead
        </h2>
        <EmptyState reason="no_data" hint="The lead appears after the first scoring cycle." />
      </section>
    );
  }
  const s = row.scores;
  return (
    <section aria-labelledby="lead" className="space-y-4">
      <h2 id="lead" className="label text-ink-muted">
        Lead · <LabelTag label={s.label} />
      </h2>
      <p className="font-display text-6xl leading-[0.95]">
        <Link href={`/index/${row.entity.id}`} className="hover:text-accent">
          {row.entity.canonical_name}
        </Link>
      </p>
      {row.entity.parent ? <p className="label text-ink-muted">{row.entity.parent.canonical_name}</p> : null}
      <dl className="flex flex-wrap gap-x-6 gap-y-1">
        {[
          ["Vel", <Score key="v" value={s.velocity} />],
          ["14d", <Change key="c" value={s.change_14d} />],
          ["Conf", <ConfidenceTag key="b" band={s.confidence_band} />],
        ].map(([k, v]) => (
          <div key={k as string} className="flex items-baseline gap-2">
            <dt className="label text-ink-muted">{k}</dt>
            <dd className="text-xl">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="text-sm text-ink-muted">
        Signals: {row.contributing_signals.map(humanize).join(", ") || "—"}
        {s.missing_signals.length ? ` · missing: ${s.missing_signals.map(humanize).join(", ")}` : ""}
      </p>
      <Link href={`/index/${row.entity.id}`} className="label inline-block border border-ink px-4 py-2">
        Read dossier →
      </Link>
    </section>
  );
}

function ReportGroup({ title, rows }: { title: string; rows: ReportRow[] }) {
  return (
    <section aria-label={title} className="space-y-3">
      <h3 className="label border-b border-ink pb-1">{title}</h3>
      {rows.length === 0 ? (
        <p className="text-sm text-ink-muted">Nothing in this group this cycle.</p>
      ) : (
        <ol className="space-y-6">
          {rows.map((r) => (
            <li key={r.entity.id}>
              <p className="flex items-baseline justify-between gap-2">
                <Link href={`/index/${r.entity.id}`} className="font-medium hover:text-accent hover:underline">
                  {r.entity.canonical_name}
                </Link>
                <Change value={r.scores.change_14d} />
              </p>
              <LabelTag label={r.scores.label} />
              {r.drivers.length ? <EvidenceList items={r.drivers} limit={3} /> : null}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
