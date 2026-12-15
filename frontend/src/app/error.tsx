"use client";

// Last-resort error boundary; data views render their own ErrorState first.
export default function Error({ reset }: { error: Error; reset: () => void }) {
  return (
    <div role="alert" className="space-y-4">
      <p className="label text-error">Something went wrong</p>
      <p>The page failed to render. If the backend is down, run <code>docker compose up -d</code>.</p>
      <button type="button" onClick={reset} className="label border border-ink px-4 py-2">Try again</button>
    </div>
  );
}
