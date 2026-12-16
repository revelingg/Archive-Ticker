import { compact, humanize, shortDate } from "@/lib/format";
import { latestPoint, pointStatus, splitSeries, toChartRows, type Cadence, type PointStatus, type Series } from "@/lib/trends";
import { SignalChart } from "./SignalChart";

/** Quality word for anything not measured, and the stale marker with its age (§7); colour is never alone. */
export function PointQuality({ status }: { status: PointStatus }) {
  return (
    <span className="label">
      <span className={status.partial ? "text-stale" : "text-ink-muted"}>{humanize(status.quality)}</span>
      {status.stale === null ? (
        <span className="text-stale"> · Freshness unknown · {status.age} ago</span>
      ) : status.stale ? (
        <span className="text-stale">
          {" · "}
          <span aria-hidden="true">◐ </span>Stale · {status.age}
        </span>
      ) : (
        <span className="text-ink-muted"> · {status.age} ago</span>
      )}
    </span>
  );
}

type Props = { family: string; series: Series[]; cadence: Cadence; now?: Date };

/** A signal family: one chart per series with history, and single observations as a latest-value list. */
export function FamilySignals({ family, series, cadence, now }: Props) {
  const status = (s: Series) => {
    const p = latestPoint(s);
    return p ? pointStatus(p, cadence?.[s.source.id], now, cadence !== null) : null;
  };
  const { charted, snapshots } = splitSeries(series);
  return (
    <section aria-label={humanize(family)} className="space-y-4 border-t border-rule pt-3">
      <h3 className="label">{humanize(family)}</h3>
      {charted.length ? (
        <div className="grid gap-6 lg:grid-cols-2">
          {charted.map((s, i) => {
            const { rows, lines } = toChartRows([s]);
            const st = status(s);
            return (
              <div key={`${s.metric_name}-${i}`}>
                <SignalChart rows={rows} line={lines[0]} />
                {st ? (
                  <p className="text-xs text-ink-muted">
                    Latest point: <PointQuality status={st} />
                  </p>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : null}
      {snapshots.length ? (
        <div>
          <p className="text-xs text-ink-muted">
            Single observations so far: a trend line needs at least two collections.
          </p>
          <table className="mt-2 w-full text-left text-sm">
            <caption className="sr-only">{humanize(family)}: latest single observations</caption>
            <thead>
              <tr className="border-b border-ink">
                {["Metric", "Source", "Value", "Measured at", "Quality"].map((h) => (
                  <th key={h} scope="col" className="label py-1 pr-4 text-ink-muted">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {snapshots.map((s, i) => {
                const p = latestPoint(s);
                const st = status(s);
                return (
                  <tr key={`${s.metric_name}-${i}`} className="border-b border-rule">
                    <th scope="row" className="py-1 pr-4 font-normal">
                      {humanize(s.metric_name)}
                    </th>
                    <td className="py-1 pr-4 text-ink-muted">{s.source.name}</td>
                    <td className="num py-1 pr-4">
                      {p && p.value !== null ? (
                        `${compact(p.value)} ${s.unit}`
                      ) : (
                        <span className="text-ink-muted" title={humanize(p?.quality_status ?? "unknown")}>
                          —<span className="sr-only">{humanize(p?.quality_status ?? "unknown")}</span>
                        </span>
                      )}
                    </td>
                    <td className="num py-1 pr-4 text-xs">{p ? shortDate(p.measured_at) : "—"}</td>
                    <td className="py-1">{st ? <PointQuality status={st} /> : null}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}
