import Link from "next/link";
import { io } from "next/cache";
import { Suspense } from "react";
import { api } from "@/lib/api/client";
import { read } from "@/lib/api/reads";
import { dateTime } from "@/lib/format";
import { NavLinks, NavList } from "./NavLinks";

/** Masthead with folio and ticker band (FRONTEND_DESIGN_SYSTEM.md §4). */
export function Masthead() {
  return (
    <header className="border-b-2 border-ink">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-baseline justify-between gap-2 px-4 pt-6 pb-3 md:px-12">
        <Link href="/" className="font-display text-3xl tracking-tight">
          Archive Ticker
        </Link>
        <Suspense fallback={<span className="label text-ink-muted">Local MVP</span>}>
          <Folio />
        </Suspense>
      </div>
      <Suspense fallback={null}>
        <TickerBand />
      </Suspense>
      <Suspense fallback={<NavList path="" />}>
        <NavLinks />
      </Suspense>
    </header>
  );
}

// "Data as of" is the last successful collection, not the page render time.
async function Folio() {
  await io();
  const res = await read(api.GET("/api/v1/dashboard/overview"));
  const asOf = res.ok ? res.data.data_as_of : null;
  return (
    <span className="label text-ink-muted">
      Local MVP · {asOf ? `Data as of ${dateTime(asOf)}` : res.ok ? "No data collected yet" : "Backend unreachable"}
    </span>
  );
}

type Tick = { entity?: { id?: string; canonical_name?: string }; velocity?: number | null; change_7d?: number | null };

// Real movers only; hidden when empty. Reduced motion is handled globally (no animation).
async function TickerBand() {
  await io();
  const res = await read(api.GET("/api/v1/dashboard/overview"));
  const ticks = (res.ok ? (res.data.ticker ?? []) : []) as Tick[];
  if (!ticks.length) return null;
  return (
    <div className="border-t border-rule bg-surface" aria-label="Ticker: biggest movers">
      <ul className="mx-auto flex max-w-[1440px] gap-6 overflow-x-auto px-4 py-2 md:px-12">
        {ticks.map((t, i) => {
          const c = t.change_7d;
          return (
            <li key={t.entity?.id ?? i} className="label whitespace-nowrap">
              {t.entity?.id ? <Link href={`/index/${t.entity.id}`}>{t.entity.canonical_name}</Link> : t.entity?.canonical_name}{" "}
              <span className="num">
                {c === null || c === undefined ? "—" : `${c >= 0 ? "▲" : "▼"}${Math.abs(c).toFixed(1)}%`}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
