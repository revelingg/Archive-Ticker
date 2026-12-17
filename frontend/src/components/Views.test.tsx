import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { components } from "@/lib/api/schema";
import { collectAll, type Read } from "@/lib/pages";
import type { TrendRow } from "@/lib/trends";
import { BoardView } from "./BoardView";
import { DetailView } from "./DetailView";

type ScoreSet = TrendRow["scores"];
const scores = (over: Partial<ScoreSet>): ScoreSet => ({
  change_14d: null,
  seasonal_context: null,
  popularity: null,
  velocity: null,
  acceleration: null,
  confidence: null,
  confidence_band: null,
  label: "insufficient_data",
  window_start: "2026-12-01T00:00:00Z",
  window_end: "2026-12-15T00:00:00Z",
  calculated_at: "2026-12-15T00:00:00Z",
  score_version: "v0",
  missing_signals: [],
  ...over,
});
const entity = (name: string) => ({
  id: name,
  canonical_name: name,
  entity_type: "designer",
  slug: name,
  category: null,
  origin: "seed" as const,
  parent: null,
});
const row = (name: string, over: Partial<ScoreSet>): TrendRow => ({
  entity: entity(name),
  scores: scores(over),
  change_7d: null,
  change_14d: null,
  change_30d: null,
  contributing_signals: [],
  contributing_sources: [],
  freshness: { last_collected_at: null, expected_cadence_hours: null, is_stale: null },
});
const failed = { ok: false as const, message: "The backend is unreachable." };
const emptyReport = { ok: true as const, data: { cycle_end: null, buy_or_source: [], watch: [], peaking_or_fading: [] } };

describe("BoardView", () => {
  it("ranks an item from a later page first and makes it the biggest mover", async () => {
    const pages: Record<string, Read<{ items: TrendRow[]; page: { next_cursor: string | null } }>> = {
      start: { ok: true, data: { items: [row("Small", { label: "stable", change_14d: 2, velocity: 20 })], page: { next_cursor: "p2" } } },
      p2: { ok: true, data: { items: [row("Big", { label: "rising", change_14d: 40, velocity: 90 })], page: { next_cursor: null } } },
    };
    const trends = await collectAll((c) => Promise.resolve(pages[c ?? "start"]));
    render(<BoardView trends={trends} report={emptyReport} />);
    const names = within(screen.getByRole("table")).getAllByRole("rowheader").map((h) => h.textContent);
    expect(names[0]).toBe("Big");
    expect(within(screen.getByRole("region", { name: "Biggest movers" })).getAllByRole("link")[0].textContent).toBe("Big");
  });

  it("keeps the board when the report fails, and shows the report error with a retry", () => {
    render(<BoardView trends={{ ok: true, data: [row("A", { label: "stable", change_14d: 1, velocity: 10 })] }} report={failed} />);
    expect(screen.getByRole("table")).toBeTruthy();
    const region = screen.getByRole("region", { name: "What's moving now" });
    expect(within(region).getByRole("alert").textContent).toContain("unreachable");
    expect(within(region).getByRole("link", { name: "Retry" }).getAttribute("href")).toBe("/");
  });
});

describe("DetailView", () => {
  const trend: components["schemas"]["TrendDetail"] = {
    entity: entity("Saint Laurent"),
    current: scores({}),
    history: [],
    components: {},
    explanation_summary: null,
    related: [],
    freshness: { last_collected_at: null, expected_cadence_hours: null, is_stale: null },
  };
  const okPosts = { ok: true as const, data: { items: [], page: { limit: 50, next_cursor: null } } };

  it("with observations failed, claims nothing about collected data and offers a retry for the history", () => {
    render(<DetailView trend={trend} obs={failed} posts={okPosts} retryHref="/index/x" />);
    expect(screen.queryByText(/No search history has been collected/)).toBeNull();
    const history = screen.getByRole("region", { name: "Search history" });
    expect(within(history).getByRole("link", { name: "Retry" }).getAttribute("href")).toBe("/index/x");
  });

  it("with posts failed, keeps the summary and says post themes are missing, with a retry", () => {
    render(<DetailView trend={trend} obs={{ ok: true, data: { series: [] } }} posts={failed} retryHref="/index/x" />);
    expect(screen.getByText(/There isn't enough recent data/)).toBeTruthy();
    const why = screen.getByRole("region", { name: "Why it's trending" });
    expect(within(why).getByRole("alert").textContent).toContain("post themes are missing");
    expect(within(why).getByRole("link", { name: "Retry" }).getAttribute("href")).toBe("/index/x");
  });

  it("with one search reading, the summary gives its date and the chart area says one reading, not 'no history'", () => {
    const one: components["schemas"]["Series"] = {
      source: { id: "s", name: "internal" },
      metric_name: "trends_interest_index",
      signal_family: "search_interest",
      unit: "index",
      geography: null,
      language: null,
      methodology_version: "v0",
      window_seconds: null,
      points: [
        { measured_at: "2026-11-01T00:00:00Z", value: 40, quality_status: "measured", value_nature: "normalized", collected_at: "2026-11-01T00:00:00Z" },
      ],
    };
    render(<DetailView trend={trend} obs={{ ok: true, data: { series: [one] } }} posts={okPosts} retryHref="/index/x" />);
    expect(screen.getByText(/Search history goes back to November 2026/)).toBeTruthy();
    const history = screen.getByRole("region", { name: "Search history" });
    expect(within(history).getByText(/Not enough comparable search readings yet/)).toBeTruthy();
    expect(within(history).queryByText(/No search history collected/)).toBeNull();
  });

  it("with two one-point series (separate searches), never says no history was collected", () => {
    const point = (geography: string, at: string): components["schemas"]["Series"] => ({
      source: { id: "s", name: "internal" },
      metric_name: "trends_interest_index",
      signal_family: "search_interest",
      unit: "index",
      geography,
      language: null,
      methodology_version: "v0",
      window_seconds: null,
      points: [{ measured_at: at, value: 30, quality_status: "measured", value_nature: "normalized", collected_at: at }],
    });
    render(
      <DetailView
        trend={trend}
        obs={{ ok: true, data: { series: [point("US", "2026-10-01T00:00:00Z"), point("GB", "2026-11-01T00:00:00Z")] } }}
        posts={okPosts}
        retryHref="/index/x"
      />,
    );
    expect(screen.getByText(/Search history goes back to October 2026/)).toBeTruthy();
    const history = screen.getByRole("region", { name: "Search history" });
    expect(within(history).getByText(/Not enough comparable search readings yet/)).toBeTruthy();
    expect(within(history).queryByText(/No search history collected/)).toBeNull();
  });
});
