import Link from "next/link";
import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import type { components } from "@/lib/api/schema";
import type { TrendRow } from "@/lib/trends";
import { rankBoard } from "@/lib/words";
import { Board } from "@/components/Board";
import { EmptyState, ErrorState, LoadingRows } from "@/components/States";
import { Change, Status } from "@/components/TrendBits";

type ReportRow = components["schemas"]["ReportRow"];

export default function BoardPage() {
  return (
    <div className="space-y-10">
      <header>
        <p className="label text-ink-muted">Board</p>
        <h1 className="font-display text-5xl leading-none">What&apos;s trending</h1>
      </header>
      <Suspense fallback={<LoadingRows rows={8} />}>
        <BoardContent />
      </Suspense>
    </div>
  );
}

// Uncached per-request reads: every scored trend and the latest "what's moving now" report.
async function BoardContent() {
  await io();
  const [trends, report] = await Promise.all([
    read(api.GET("/api/v1/trends", { params: { query: { limit: 200 } } })),
    read(api.GET("/api/v1/reports/moving-now")),
  ]);
  if (!trends.ok) return <ErrorState message={trends.message} retryHref="/" />;
  const rows = rankBoard(trends.data.items);
  if (!rows.length) return <EmptyState reason="no_data" hint="Trends appear after the first collection and scoring." />;

  const movers = rows
    .filter((r) => r.scores.change_14d !== null)
    .sort((a, b) => Math.abs(b.scores.change_14d!) - Math.abs(a.scores.change_14d!))
    .slice(0, 3);
  const groups: [string, ReportRow[]][] = report.ok
    ? [
        ["Buy or source", report.data.buy_or_source ?? []],
        ["Watch", report.data.watch ?? []],
        ["Peaking or fading", report.data.peaking_or_fading ?? []],
      ]
    : [];
  const anyMoving = groups.some(([, g]) => g.length);

  return (
    <>
      {movers.length ? (
        <section aria-labelledby="movers" className="space-y-3">
          <h2 id="movers" className="label">
            Biggest movers
          </h2>
          <ul className="grid gap-4 md:grid-cols-3">
            {movers.map((r) => (
              <MoverCard key={r.entity.id} row={r} />
            ))}
          </ul>
        </section>
      ) : null}

      {anyMoving ? (
        <section aria-labelledby="moving" className="grid gap-8 md:grid-cols-3">
          <h2 id="moving" className="sr-only">
            What&apos;s moving now
          </h2>
          {groups.map(([title, g]) =>
            g.length ? (
              <div key={title} className="space-y-2">
                <h3 className="label border-b border-ink pb-1">{title}</h3>
                <ul className="space-y-1">
                  {g.map((r) => (
                    <li key={r.entity.id} className="flex items-baseline justify-between gap-2">
                      <Link href={`/index/${r.entity.id}`} className="hover:text-accent hover:underline">
                        {r.entity.canonical_name}
                      </Link>
                      <Change value={r.scores.change_14d} />
                    </li>
                  ))}
                </ul>
              </div>
            ) : null,
          )}
        </section>
      ) : null}

      <section aria-labelledby="all" className="space-y-3">
        <div className="flex items-baseline justify-between">
          <h2 id="all" className="label">
            All tracked ({rows.length})
          </h2>
          <Link href="/index" className="label text-ink-muted hover:text-ink">
            Filter and sort →
          </Link>
        </div>
        <Board rows={rows} caption="Every tracked item, ranked by momentum" />
      </section>
    </>
  );
}

function MoverCard({ row }: { row: TrendRow }) {
  const s = row.scores;
  return (
    <li className="border border-ink bg-surface p-4">
      <Link href={`/index/${row.entity.id}`} className="font-display text-3xl leading-tight hover:text-accent">
        {row.entity.canonical_name}
      </Link>
      {row.entity.parent && row.entity.entity_type !== "designer" ? (
        <p className="text-xs text-ink-muted">{row.entity.parent.canonical_name}</p>
      ) : null}
      <p className="mt-3 flex items-baseline justify-between">
        <Change value={s.change_14d} className="text-2xl" />
        <Status label={s.label} />
      </p>
      <p className="mt-1 text-xs text-ink-muted">Change in searches over the last two weeks</p>
    </li>
  );
}
