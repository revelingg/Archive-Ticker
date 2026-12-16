import { dateTime, humanize } from "@/lib/format";
import type { SourceStatus } from "@/lib/trends";
import { FreshnessTag } from "./TrendBits";

// Health words with a marker shape, so state never depends on colour alone (§9).
const HEALTH: Record<string, { mark: string; tone: string }> = {
  healthy: { mark: "●", tone: "text-ink" },
  delayed: { mark: "◐", tone: "text-stale" },
  rate_limited: { mark: "◐", tone: "text-stale" },
  auth_required: { mark: "▲", tone: "text-error" },
  failed: { mark: "✕", tone: "text-error" },
  disabled: { mark: "○", tone: "text-ink-muted" },
  pending_approval: { mark: "○", tone: "text-ink-muted" },
  never_run: { mark: "○", tone: "text-ink-muted" },
};

export function HealthTag({ health }: { health: string }) {
  const h = HEALTH[health] ?? { mark: "?", tone: "text-ink-muted" };
  return (
    <span className={`label ${h.tone}`}>
      <span aria-hidden="true">{h.mark} </span>
      {humanize(health)}
    </span>
  );
}

/** Provider table: approval, derived health, last success and the last error (W7). */
export function SourceTable({ sources }: { sources: SourceStatus[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse bg-surface text-left text-sm">
        <caption className="sr-only">Data sources and their health</caption>
        <thead>
          <tr className="border-b-2 border-ink">
            {["Source", "Provider", "Approval", "Enabled", "Health", "Last success", "Freshness", "Last run"].map((h) => (
              <th key={h} scope="col" className="label px-3 py-2 text-ink-muted">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sources.map((s) => (
            <tr key={s.id} className="border-b border-rule align-baseline">
              <th scope="row" className="px-3 py-2 font-medium">
                {s.name}
              </th>
              <td className="px-3 py-2">{s.provider_type}</td>
              <td className="px-3 py-2">{humanize(s.approval_status)}</td>
              <td className="px-3 py-2">{s.enabled ? "Yes" : "No"}</td>
              <td className="px-3 py-2">
                <HealthTag health={s.health} />
              </td>
              <td className="px-3 py-2 num text-xs">{s.last_success_at ? dateTime(s.last_success_at) : "Never"}</td>
              <td className="px-3 py-2">
                <FreshnessTag freshness={s.freshness} />
              </td>
              <td className="px-3 py-2">
                {s.last_run ? (
                  <>
                    <span>{humanize(s.last_run.status)}</span>
                    {s.last_run.error_summary ? (
                      <p className="text-xs text-error">{s.last_run.error_summary}</p>
                    ) : null}
                  </>
                ) : (
                  <span className="text-ink-muted">No runs yet</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
