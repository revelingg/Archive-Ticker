import Link from "next/link";
import { typeLabel } from "@/lib/taxonomy";
import { indexHref, nextSort, type IndexParams, type SortKey, type TrendRow } from "@/lib/trends";
import { dateTime } from "@/lib/format";
import { Change, ConfidenceTag, FreshnessTag, LabelTag, Score } from "./TrendBits";

type Col = { label: string; sort?: SortKey; numeric?: boolean };
// Columns follow specification §10.1 (FRONTEND_DESIGN_SYSTEM.md §5 Index).
const COLS: Col[] = [
  { label: "Entity" },
  { label: "Designer" },
  { label: "Category" },
  { label: "Pop", sort: "popularity", numeric: true },
  { label: "Vel", sort: "velocity", numeric: true },
  { label: "Acc", sort: "acceleration", numeric: true },
  { label: "Conf", sort: "confidence" },
  { label: "Label" },
  { label: "7d", sort: "change_7d", numeric: true },
  { label: "30d", numeric: true },
  { label: "Sources" },
  { label: "Updated", sort: "calculated_at" },
];

/** The ranked trend table; with `params`, headers become sort links for the Index. */
export function TrendTable({ rows, params, caption }: { rows: TrendRow[]; params?: IndexParams; caption: string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse bg-surface text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b-2 border-ink">
            {COLS.map((c) => (
              <HeaderCell key={c.label} col={c} params={params} />
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.entity.id} className="border-b border-rule align-baseline hover:bg-paper/60">
              <th scope="row" className="px-3 py-2 font-medium">
                <Link href={`/index/${r.entity.id}`} className="hover:text-accent hover:underline">
                  {r.entity.canonical_name}
                </Link>
              </th>
              <td className="px-3 py-2">{designerOf(r)}</td>
              <td className="px-3 py-2">{r.entity.category ?? typeLabel(r.entity.entity_type)}</td>
              <td className="px-3 py-2 text-right">
                <Score value={r.scores.popularity} />
              </td>
              <td className="px-3 py-2 text-right">
                <Score value={r.scores.velocity} />
              </td>
              <td className="px-3 py-2 text-right">
                <Score value={r.scores.acceleration} />
              </td>
              <td className="px-3 py-2">
                <ConfidenceTag band={r.scores.confidence_band} />
              </td>
              <td className="px-3 py-2">
                <LabelTag label={r.scores.label} />
              </td>
              <td className="px-3 py-2 text-right">
                <Change value={r.change_7d} />
              </td>
              <td className="px-3 py-2 text-right">
                <Change value={r.change_30d} />
              </td>
              <td className="px-3 py-2 text-ink-muted">{r.contributing_sources.map((s) => s.name).join(", ") || "—"}</td>
              <td className="px-3 py-2 whitespace-nowrap">
                <span className="num text-xs">{dateTime(r.scores.calculated_at)}</span>{" "}
                {r.freshness.is_stale ? <FreshnessTag freshness={r.freshness} /> : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function designerOf(r: TrendRow) {
  if (r.entity.entity_type === "designer") return "—";
  const p = r.entity.parent;
  return p ? p.canonical_name : "—";
}

function HeaderCell({ col, params }: { col: Col; params?: IndexParams }) {
  const align = col.numeric ? "text-right" : "";
  if (!params || !col.sort) {
    return (
      <th scope="col" className={`label px-3 py-2 text-ink-muted ${align}`}>
        {col.label}
      </th>
    );
  }
  const active = params.sort.replace(/^-/, "") === col.sort;
  const desc = params.sort.startsWith("-");
  const ariaSort = active ? (desc ? "descending" : "ascending") : "none";
  return (
    <th scope="col" aria-sort={ariaSort} className={`label px-3 py-2 ${align}`}>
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
