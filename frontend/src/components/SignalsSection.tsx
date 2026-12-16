import { byFamily, type Cadence, type Series } from "@/lib/trends";
import { FamilySignals } from "./FamilySignals";
import { EmptyState, ErrorState } from "./States";

type Props = {
  series: { ok: true; data: Series[] } | { ok: false; message: string };
  cadence: { ok: true; data: Cadence } | { ok: false; message: string };
  retryHref: string;
  now?: Date;
};

/**
 * Dossier signals. If only the sources read fails, observations stay visible but staleness becomes
 * "unknown" and an inline freshness error offers a retry (§7: values are never shown as fresh by default).
 */
export function SignalsSection({ series, cadence, retryHref, now }: Props) {
  if (!series.ok) return <ErrorState message={series.message} retryHref={retryHref} />;
  const withPoints = series.data.filter((s) => s.points.length);
  if (!withPoints.length) return <EmptyState reason="no_data" hint="No observations collected yet for this period." />;
  return (
    <div className="space-y-8">
      {!cadence.ok ? (
        <ErrorState
          message={`Freshness unavailable: source cadences could not be loaded (${cadence.message}). Stale markers cannot be shown until they load.`}
          retryHref={retryHref}
        />
      ) : null}
      {byFamily(withPoints).map(([family, group]) => (
        <FamilySignals
          key={family}
          family={family}
          series={group}
          cadence={cadence.ok ? cadence.data : null}
          now={now}
        />
      ))}
    </div>
  );
}
