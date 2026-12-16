import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { EmptyState, ErrorState, LoadingRows } from "@/components/States";
import { SourceTable } from "@/components/SourceTable";

export default function SourcesPage() {
  return (
    <div className="space-y-8">
      <header>
        <p className="label text-ink-muted">Sources</p>
        <h1 className="font-display text-5xl leading-none">Data health</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink-muted">
          Health is derived from each source&apos;s recent runs and approval. A source that is not approved or not enabled is
          never collected.
        </p>
      </header>
      <Suspense fallback={<LoadingRows rows={5} />}>
        <SourcesResults />
      </Suspense>
    </div>
  );
}

// Uncached per-request read of GET /sources.
async function SourcesResults() {
  await io();
  const res = await read(api.GET("/api/v1/sources"));
  if (!res.ok) return <ErrorState message={res.message} retryHref="/sources" />;
  if (res.data.items.length === 0) return <EmptyState reason="no_data" hint="No sources are registered." />;
  return <SourceTable sources={res.data.items} />;
}
