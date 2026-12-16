import { compact, humanize, shortDate } from "@/lib/format";
import { latestPoint, splitSeries, toChartRows, type Series } from "@/lib/trends";
import { SignalChart } from "./SignalChart";

/** A signal family: one chart per series with history, and single observations as a latest-value list. */
export function FamilySignals({ family, series }: { family: string; series: Series[] }) {
  const { charted, snapshots } = splitSeries(series);
  return (
    <section aria-label={humanize(family)} className="space-y-4 border-t border-rule pt-3">
      <h3 className="label">{humanize(family)}</h3>
      {charted.length ? (
        <div className="grid gap-6 lg:grid-cols-2">
          {charted.map((s, i) => {
            const { rows, lines } = toChartRows([s]);
            return <SignalChart key={`${s.metric_name}-${i}`} rows={rows} line={lines[0]} />;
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
                {["Metric", "Source", "Value", "Measured"].map((h) => (
                  <th key={h} scope="col" className="label py-1 pr-4 text-ink-muted">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {snapshots.map((s, i) => {
                const p = latestPoint(s);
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
                    <td className="num py-1 text-xs">{p ? shortDate(p.measured_at) : "—"}</td>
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
