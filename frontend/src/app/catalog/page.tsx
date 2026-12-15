import Link from "next/link";
import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { toActionError } from "@/lib/api/errors";
import { ENTITY_TYPES, typeLabel } from "@/lib/taxonomy";
import { EmptyState, ErrorState, LoadingRows } from "@/components/States";
import { AddEntityForm } from "./AddEntityForm";

type Search = Promise<{ [key: string]: string | string[] | undefined }>;
const first = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v) || undefined;

export default function CatalogPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="space-y-8">
      <header>
        <p className="label text-ink-muted">Catalog</p>
        <h1 className="font-display text-5xl leading-none">Monitored entities</h1>
      </header>
      <AddEntityForm />
      <Suspense fallback={<LoadingRows />}>
        <CatalogResults searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

// Uncached read of the catalog list; runs per request inside Suspense.
async function CatalogResults({ searchParams }: { searchParams: Search }) {
  await io(); // request-time only: keeps the API read (and its clock/random use) out of the prerender
  const sp = await searchParams;
  const q = first(sp.q);
  const type = first(sp.type);
  const cursor = first(sp.cursor);

  let result;
  try {
    result = await api.GET("/api/v1/entities", {
      params: { query: { q: q ? [q] : undefined, entity_type: type ? [type] : undefined, cursor, limit: 25 } },
    });
  } catch (e) {
    return <ErrorState message={toActionError(e).message} />;
  }
  if (result.error || !result.data) return <ErrorState message={toActionError(result.error).message} />;

  const { items, page } = result.data;
  const filtered = Boolean(q || type);
  const nextHref = page.next_cursor
    ? `/catalog?${new URLSearchParams({ ...(q && { q }), ...(type && { type }), cursor: page.next_cursor })}`
    : null;

  return (
    <section aria-label="Catalog results" className="space-y-4">
      <form method="get" className="flex flex-wrap items-end gap-4">
        <label>
          <span className="label block text-ink-muted">Search names and aliases</span>
          <input name="q" defaultValue={q} className="mt-1 border border-ink bg-surface px-3 py-2" />
        </label>
        <label>
          <span className="label block text-ink-muted">Type</span>
          <select name="type" defaultValue={type ?? ""} className="mt-1 border border-ink bg-surface px-3 py-2">
            <option value="">All</option>
            {ENTITY_TYPES.map((t) => (
              <option key={t} value={t}>
                {typeLabel(t)}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" className="label border border-ink px-4 py-2 active:scale-[0.98]">
          Filter
        </button>
        {filtered ? (
          <Link href="/catalog" className="label text-ink-muted underline">
            Clear
          </Link>
        ) : null}
      </form>

      {items.length === 0 ? (
        <EmptyState reason={filtered ? "no_match" : "no_data"} />
      ) : (
        <table className="w-full border-collapse bg-surface text-left">
          <thead>
            <tr className="border-b-2 border-ink">
              {["Name", "Type", "Origin", "Status", "Monitoring"].map((h) => (
                <th key={h} scope="col" className="label px-3 py-2 text-ink-muted">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((e) => (
              <tr key={e.id} className="border-b border-rule">
                <td className="px-3 py-2">
                  <Link href={`/catalog/${e.id}`} className="hover:text-accent">
                    {e.canonical_name}
                  </Link>
                </td>
                <td className="px-3 py-2">{typeLabel(e.entity_type)}</td>
                <td className="label px-3 py-2 text-ink-muted">{e.origin}</td>
                <td className="px-3 py-2">{e.status}</td>
                <td className="px-3 py-2">{e.monitoring ? "On" : "Paused"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <nav aria-label="Pagination" className="flex gap-6">
        {cursor ? (
          <Link href={`/catalog?${new URLSearchParams({ ...(q && { q }), ...(type && { type }) })}`} className="label underline">
            First page
          </Link>
        ) : null}
        {nextHref ? (
          <Link href={nextHref} className="label underline">
            Next page →
          </Link>
        ) : null}
      </nav>
    </section>
  );
}
