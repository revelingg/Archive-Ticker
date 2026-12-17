"use client";

import { useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ChartRow } from "@/lib/trends";
import { inRange, RANGES, searchAxis } from "@/lib/words";

const day = new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "short", year: "2-digit", timeZone: "UTC" });

/**
 * Google search interest on the Google Trends 0–100 scale, with stock-style range buttons.
 * Gaps (null points) break the line; nothing is interpolated.
 */
export function SearchChart({
  rows,
  dataKey,
  rising,
  display,
}: {
  rows: ChartRow[];
  dataKey: string;
  rising: boolean | null;
  display: boolean;
}) {
  const axis = searchAxis(display);
  const [range, setRange] = useState<(typeof RANGES)[number]["key"]>("3m");
  const days = RANGES.find((r) => r.key === range)!.days;
  const data = inRange(rows, days);
  const color = rising === null ? "#121212" : rising ? "#12733a" : "#b42318";
  return (
    <figure className="space-y-3">
      <div className="flex items-baseline justify-between gap-4">
        <figcaption className="text-sm text-ink-muted">
          {axis.caption}
        </figcaption>
        <div role="group" aria-label="Chart range" className="flex gap-1">
          {RANGES.map((r) => (
            <button
              key={r.key}
              type="button"
              aria-pressed={range === r.key}
              onClick={() => setRange(r.key)}
              className={`label px-2 py-1 ${range === r.key ? "bg-ink text-paper" : "text-ink-muted hover:text-ink"}`}
            >
              {r.label}
            </button>
          ))}
        </div>
      </div>
      <div className="h-64" role="img" aria-label={`Search interest, ${data.length} points in the selected range`}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="#d8d4cc" vertical={false} />
            <XAxis
              dataKey="t"
              type="number"
              scale="time"
              domain={["dataMin", "dataMax"]}
              tickFormatter={(t: number) => day.format(t).toUpperCase()}
              tick={{ fontSize: 10, fontFamily: "var(--font-geist-mono)" }}
              stroke="#5b5955"
              minTickGap={32}
            />
            <YAxis domain={axis.domain} allowDataOverflow={axis.allowDataOverflow} ticks={display ? [0, 25, 50, 75, 100] : undefined} tick={{ fontSize: 10, fontFamily: "var(--font-geist-mono)" }} stroke="#5b5955" width={32} />
            <Tooltip
              labelFormatter={(t) => day.format(Number(t)).toUpperCase()}
              formatter={(v) => [v === null || v === undefined ? "—" : Math.round(Number(v)), "Search interest"]}
              contentStyle={{ fontSize: 12, border: "1px solid #121212", borderRadius: 0 }}
            />
            <Area
              dataKey={dataKey}
              stroke={color}
              fill={color}
              fillOpacity={0.08}
              strokeWidth={1.5}
              connectNulls={false}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
