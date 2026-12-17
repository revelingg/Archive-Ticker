import Link from "next/link";
import { io } from "next/cache";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { DetailView } from "@/components/DetailView";
import { ErrorState, LoadingRows } from "@/components/States";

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
  return <DetailView trend={trend.data} obs={obs} posts={posts} retryHref={`/index/${entityId}`} />;
}

