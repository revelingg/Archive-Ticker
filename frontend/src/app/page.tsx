import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { LoadingRows } from "@/components/States";
import { BoardView } from "@/components/BoardView";
import { collectAll } from "@/lib/pages";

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

// Uncached per-request reads: every page of trends (the board must rank all of them) and the report.
async function BoardContent() {
  await io();
  const [trends, report] = await Promise.all([
    collectAll((cursor) => read(api.GET("/api/v1/trends", { params: { query: { limit: 200, cursor } } }))),
    read(api.GET("/api/v1/reports/moving-now")),
  ]);
  return <BoardView trends={trends} report={report} />;
}
