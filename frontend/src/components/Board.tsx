import Link from "next/link";
import { indexHref, nextSort, type IndexParams, type SortKey, type TrendRow } from "@/lib/trends";
import { confidenceWord, rankBoard } from "@/lib/words";
import { Change, DataAge, Momentum, Status } from "./TrendBits";

type Col = { label: string; sort?: SortKey; className?: string };
// The market board (D-016): what is trending and how strongly; no provenance columns.
const COLS: Col[] = [
  { label: "#", className: "w-10" },
  { label: "Name" },
  { label: "Trend" },
  { label: "2-week change", className: "text-right" },
  { label: "Momentum", sort: "velocity" },
  { label: "Confidence", sort: "confidence" },
  { label: "Updated" },
];

/** Every scored seed, ranked; the name links to its detail page. With `params`, some headers sort. */
export function Board({ rows, params, caption }: { rows: TrendRow[]; params?: IndexParams; caption: string }) {
  const ordered = params ? rows : rankBoard(rows);
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse bg-surface text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b-2 border-ink">
            {COLS.map((c) => (
              <Header key={c.label} col={c} params={params} />
            ))}
          </tr>
        </thead>
        <tbody>
          {ordered.map((r, i) => (
            <tr key={r.entity.id} className="border-b border-rule align-middle hover:bg-paper/60">
              <td className="num px-3 py-3 text-ink-muted">{i + 1}</td>
              <th scope="row" className="px-3 py-3 font-normal">
                <Link href={`/index/${r.entity.id}`} className="text-base font-medium hover:text-accent hover:underline">
                  {r.entity.canonical_name}
                </Link>
                {r.entity.parent && r.entity.entity_type !== "designer" ? (
                  <span className="block text-xs text-ink-muted">{r.entity.parent.canonical_name}</span>
                ) : null}
              </th>
              <td className="px-3 py-3">
                <Status label={r.scores.label} />
              </td>
              <td className="px-3 py-3 text-right text-base">
                <Change value={r.scores.change_14d} />
              </td>
              <td className="px-3 py-3">
                <Momentum value={r.scores.velocity} />
              </td>
              <td className="px-3 py-3">{confidenceWord(r.scores.confidence_band)}</td>
              <td className="px-3 py-3 whitespace-nowrap">
                <DataAge freshness={r.freshness} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Header({ col, params }: { col: Col; params?: IndexParams }) {
  const cls = `label px-3 py-2 ${col.className ?? ""}`;
  if (!params || !col.sort) {
    return (
      <th scope="col" className={`${cls} text-ink-muted`}>
        {col.label}
      </th>
    );
  }
  const active = params.sort.replace(/^-/, "") === col.sort;
  const desc = params.sort.startsWith("-");
  return (
    <th scope="col" aria-sort={active ? (desc ? "descending" : "ascending") : "none"} className={cls}>
      <Link
        href={indexHref(params, { sort: nextSort(params.sort, col.sort) })}
        className={active ? "text-ink underline" : "text-ink-muted hover:text-ink"}
      >
        {col.label}
        {active ? <span aria-hidden="true">{desc ? " ↓" : " ↑"}</span> : null}
      </Link>
    </th>
  );
}
