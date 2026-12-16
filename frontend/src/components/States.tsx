// Shared empty / error / loading states (FRONTEND_DESIGN_SYSTEM.md §6 Empty state, §7 display rules).

export type EmptyReason = "no_data" | "no_match" | "not_configured" | "source_failed";

const EMPTY_COPY: Record<EmptyReason, string> = {
  no_data: "Nothing here yet.",
  no_match: "No results match these filters.",
  not_configured: "This source is not configured.",
  source_failed: "This source failed on its last run.",
};

export function EmptyState({ reason, hint }: { reason: EmptyReason; hint?: string }) {
  return (
    <div role="status" className="border-y border-rule py-10 text-center">
      <p className="label text-ink-muted">{EMPTY_COPY[reason]}</p>
      {hint ? <p className="mt-2 text-sm text-ink-muted">{hint}</p> : null}
    </div>
  );
}

// Load failures say what failed and offer a retry; earlier values are never shown as current (§7).
export function ErrorState({ message, retryHref }: { message: string; retryHref?: string }) {
  return (
    <div role="alert" className="border-y border-error py-6">
      <p className="label text-error">Error</p>
      <p className="mt-1 text-sm">{message}</p>
      {retryHref ? (
        <a href={retryHref} className="label mt-3 inline-block border border-ink px-3 py-1">
          Retry
        </a>
      ) : null}
    </div>
  );
}

export function LoadingRows({ rows = 6 }: { rows?: number }) {
  return (
    <div aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="h-10 animate-pulse border-b border-rule bg-surface/60" />
      ))}
    </div>
  );
}

// Missing values render as an em dash with a reason, never as 0 (§7).
export function Missing({ reason }: { reason: string }) {
  return (
    <span className="text-ink-muted" title={reason}>
      —<span className="sr-only">{reason}</span>
    </span>
  );
}
