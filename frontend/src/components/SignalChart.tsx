"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ChartLine, ChartRow } from "@/lib/trends";

const day = new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "short", timeZone: "UTC" });
const fmt = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });

/** One small-multiple chart for one series; nulls break the line and are never drawn as zero. */
export function SignalChart({ rows, line }: { rows: ChartRow[]; line: ChartLine }) {
  return (
    <figure>
      <div className="h-40" role="img" aria-label={`${line.label}, ${line.unit}, ${rows.length} points`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="#d8d4cc" vertical={false} />
            <XAxis
              dataKey="t"
              type="number"
              scale="time"
              domain={["dataMin", "dataMax"]}
              tickFormatter={(t: number) => day.format(t).toUpperCase()}
              tick={{ fontSize: 10, fontFamily: "var(--font-geist-mono)" }}
              stroke="#5b5955"
              minTickGap={24}
            />
            <YAxis
              tickFormatter={(v: number) => fmt.format(v)}
              tick={{ fontSize: 10, fontFamily: "var(--font-geist-mono)" }}
              stroke="#5b5955"
              width={44}
            />
            <Tooltip
              labelFormatter={(t) => day.format(Number(t)).toUpperCase()}
              formatter={(v, _n, item) => {
                const q = line.quality[Number(item?.payload?.t)];
                const shown = v === null || v === undefined ? "—" : fmt.format(Number(v));
                return [q && q !== "measured" ? `${shown} (${q})` : shown, line.unit];
              }}
              contentStyle={{ fontSize: 12, border: "1px solid #121212", borderRadius: 0 }}
            />
            <Line
              dataKey={line.key}
              stroke="#121212"
              strokeWidth={1.5}
              dot={false}
              connectNulls={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-1 text-xs text-ink-muted">{line.label}</figcaption>
    </figure>
  );
}
