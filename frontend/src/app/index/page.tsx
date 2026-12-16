import Link from "next/link";
import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { humanize } from "@/lib/format";
import { ENTITY_TYPES, typeLabel } from "@/lib/taxonomy";
import { BANDS, LABELS, SIGNALS, indexHref, indexRetryHref, isFiltered, readIndexParams, trendsQuery, type IndexParams } from "@/lib/trends";
import { EmptyState, ErrorState, LoadingRows } from "@/components/States";
import { TrendTable } from "@/components/TrendTable";

type Search = Promise<{ [key: string]: string | string[] | undefined }>;

export default function IndexPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="space-y-8">
      <header>
        <p className="label text-ink-muted">Index</p>
        <h1 className="font-display text-5xl leading-none">All trends</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink-muted">
          Momentum compares the last 14 days with the 14 before. Scores are 0–100; a dash means the score could not be
          calculated, and the reason shows on hover or focus.
        </p>
      </header>
      <Suspense fallback={<LoadingRows />}>
        <IndexResults searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

// Uncached per-request read of GET /trends with URL-driven filters and sort.
async function IndexResults({ searchParams }: { searchParams: Search }) {
  await io();
  const p = readIndexParams(await searchParams);
  const res = await read(api.GET("/api/v1/trends", { params: { query: trendsQuery(p) } }));

  return (
    <section aria-label="Trend index" className="space-y-4">
      <FilterBar p={p} />
      {!res.ok ? (
        <ErrorState message={res.message} retryHref={indexRetryHref(p)} />
      ) : res.data.items.length === 0 ? (
        <EmptyState
          reason={isFiltered(p) ? "no_match" : "no_data"}
          hint={isFiltered(p) ? undefined : "Scores appear after the first collection and scoring cycle."}
        />
      ) : (
        <>
          <TrendTable rows={res.data.items} params={p} caption="Trends, ranked; column headers sort the table" />
          {res.data.page.next_cursor ? (
            <Link href={indexHref(p, { cursor: res.data.page.next_cursor })} className="label underline">
              Next page →
            </Link>
          ) : null}
        </>
      )}
    </section>
  );
}

function FilterBar({ p }: { p: IndexParams }) {
  const select = (name: string, label: string, value: string | undefined, options: [string, string][]) => (
    <label>
      <span className="label block text-ink-muted">{label}</span>
      <select name={name} defaultValue={value ?? ""} className="mt-1 border border-ink bg-surface px-3 py-2">
        <option value="">All</option>
        {options.map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <form method="get" action="/index" className="flex flex-wrap items-end gap-4" aria-label="Filter trends">
      {p.sort !== "-velocity" ? <input type="hidden" name="sort" value={p.sort} /> : null}
      {select("type", "Type", p.type, ENTITY_TYPES.map((t) => [t, typeLabel(t)]))}
      {select("signal", "Signal", p.signal, SIGNALS.map((s) => [s, humanize(s)]))}
      {select("label", "Label", p.label, LABELS.map((l) => [l, humanize(l)]))}
      {select("band", "Confidence", p.band, BANDS.map((b) => [b, humanize(b)]))}
      <button type="submit" className="label border border-ink px-4 py-2 active:scale-[0.98]">
        Filter
      </button>
      {isFiltered(p) ? (
        <Link href={indexHref(p, { type: undefined, label: undefined, band: undefined, signal: undefined })} className="label text-ink-muted underline">
          Clear
        </Link>
      ) : null}
    </form>
  );
}
