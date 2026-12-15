import Link from "next/link";
import { notFound } from "next/navigation";
import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { toActionError } from "@/lib/api/errors";
import { typeLabel } from "@/lib/taxonomy";
import { EmptyState, ErrorState, LoadingRows, Missing } from "@/components/States";
import { AddAliasForm, AddKeywordForm, MonitoringToggle } from "./ProfileForms";

type Params = Promise<{ id: string }>;

export default function ProfilePage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<LoadingRows rows={8} />}>
      <Profile params={params} />
    </Suspense>
  );
}

// Uncached read of one entity's detail (API_CONTRACTS.md §5 Entities).
async function Profile({ params }: { params: Params }) {
  await io(); // request-time only (see catalog/page.tsx)
  const { id } = await params;
  let result;
  try {
    result = await api.GET("/api/v1/entities/{id}", { params: { path: { id } } });
  } catch (e) {
    return <ErrorState message={toActionError(e).message} />;
  }
  if (result.response.status === 404 || result.response.status === 422) notFound();
  if (result.error || !result.data) return <ErrorState message={toActionError(result.error).message} />;
  const e = result.data;

  return (
    <article className="space-y-10">
      <header className="space-y-3 border-b-2 border-ink pb-6">
        <Link href="/catalog" className="label text-ink-muted hover:text-accent">
          ← Catalog
        </Link>
        <h1 className="font-display text-5xl leading-none md:text-6xl">{e.canonical_name}</h1>
        <p className="label text-ink-muted">
          {typeLabel(e.entity_type)} · {e.origin} · {e.status}
          {e.parent ? (
            <>
              {" · part of "}
              <Link href={`/catalog/${e.parent.id}`} className="underline">
                {e.parent.canonical_name}
              </Link>
            </>
          ) : null}
        </p>
        {e.description ? <p className="max-w-prose">{e.description}</p> : null}
        <MonitoringToggle entityId={e.id} monitoring={e.monitoring} />
      </header>

      <section aria-labelledby="scores">
        <h2 id="scores" className="label text-ink-muted">
          Scores
        </h2>
        {e.latest_scores ? null : (
          <p className="mt-2">
            <Missing reason="No scores yet: scoring arrives in M4, once a source collects data." /> No scores yet.
          </p>
        )}
      </section>

      <div className="grid gap-10 md:grid-cols-2">
        <section aria-labelledby="aliases">
          <h2 id="aliases" className="label text-ink-muted">
            Aliases
          </h2>
          {e.aliases.length ? (
            <ul className="mt-2 divide-y divide-rule border-y border-rule">
              {e.aliases.map((a) => (
                <li key={a.id} className="flex justify-between py-2">
                  <span>{a.alias}</span>
                  <span className="label text-ink-muted">{a.verification_status}</span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState reason="no_data" hint="No aliases yet." />
          )}
          <AddAliasForm entityId={e.id} />
        </section>

        <section aria-labelledby="keywords">
          <h2 id="keywords" className="label text-ink-muted">
            Keywords
          </h2>
          {e.keywords.length ? (
            <ul className="mt-2 divide-y divide-rule border-y border-rule">
              {e.keywords.map((k) => (
                <li key={k.id} className="flex justify-between py-2">
                  <span>{k.keyword}</span>
                  <span className="label text-ink-muted">
                    {k.language} · {k.monitoring ? "monitored" : "paused"}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState reason="no_data" hint="No keywords yet. Add search terms to track." />
          )}
          <AddKeywordForm entityId={e.id} />
        </section>
      </div>

      <section aria-labelledby="relations">
        <h2 id="relations" className="label text-ink-muted">
          Relationships
        </h2>
        {e.relationships.length || e.children.length ? (
          <ul className="mt-2 divide-y divide-rule border-y border-rule">
            {e.relationships.map((r) => (
              <li key={`${r.type}-${r.other.id}`} className="py-2">
                {r.direction === "outgoing" ? r.type : `${r.type} (of)`}{" "}
                <Link href={`/catalog/${r.other.id}`} className="underline">
                  {r.other.canonical_name}
                </Link>
              </li>
            ))}
            {e.children.map((c) => (
              <li key={c.id} className="py-2">
                includes{" "}
                <Link href={`/catalog/${c.id}`} className="underline">
                  {c.canonical_name}
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState reason="no_data" hint="No relationships recorded." />
        )}
      </section>
    </article>
  );
}
