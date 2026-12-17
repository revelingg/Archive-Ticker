import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import type { TrendRow } from "@/lib/trends";
import { Board } from "./Board";

const row = (name: string, over: Partial<TrendRow["scores"]>, parent?: string): TrendRow => ({
  entity: {
    id: name,
    canonical_name: name,
    entity_type: parent ? "garment" : "designer",
    slug: name,
    category: null,
    origin: "seed",
    parent: parent ? { id: "p", canonical_name: parent, entity_type: "designer" } : null,
  },
  scores: {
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
  },
  change_7d: null,
  change_14d: null,
  change_30d: null,
  contributing_signals: ["search_interest"],
  contributing_sources: [{ id: "s", name: "apify_google_trends" }],
  freshness: { last_collected_at: "2026-12-15T09:00:00Z", expected_cadence_hours: 24, is_stale: true },
});

it("ranks scored rows first, colours rises and falls, and links names to the detail page", () => {
  render(
    <Board
      caption="board"
      rows={[
        row("Saint Laurent", {}),
        row("Dior Jeans", { label: "rising", change_14d: 17.39, velocity: 54, confidence_band: "low" }, "Dior"),
        row("Helmut Lang", { label: "declining", change_14d: -8, velocity: 30, confidence_band: "medium" }),
      ]}
    />,
  );
  const names = screen.getAllByRole("rowheader").map((h) => within(h).getByRole("link").textContent);
  expect(names).toEqual(["Dior Jeans", "Helmut Lang", "Saint Laurent"]);
  expect(screen.getByRole("link", { name: "Dior Jeans" }).getAttribute("href")).toBe("/index/Dior Jeans");

  const up = screen.getByText("▲+17.4%");
  const down = screen.getByText("▼−8.0%");
  expect(up.className).toContain("text-up");
  expect(down.className).toContain("text-down");
  expect(screen.getByText("Rising").className).toContain("text-up");
  expect(screen.getByText("Not enough data yet")).toBeTruthy();
  expect(screen.getByText("Early signal")).toBeTruthy();
});

it("never shows provider or API names to users (D-016)", () => {
  const { container } = render(<Board caption="board" rows={[row("Dior Jeans", { label: "stable", change_14d: 1, velocity: 50 })]} />);
  expect(container.textContent).not.toMatch(/apify|google_trends|search_interest/i);
});
