import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import type { Series } from "@/lib/trends";
import { FamilySignals } from "./FamilySignals";

const snap = (metric: string, value: number | null, quality_status: string, collected_at: string): Series => ({
  source: { id: "src-1", name: "apify_tiktok" },
  metric_name: metric,
  signal_family: "video_attention",
  unit: "count",
  geography: null,
  language: null,
  methodology_version: "v0",
  window_seconds: null,
  points: [{ measured_at: collected_at, value, quality_status, value_nature: "sampled", collected_at }],
});

it("shows a stale measured zero and a partial value with their quality and age, never as plain numbers", () => {
  render(
    <FamilySignals
      family="video_attention"
      cadence={{ "src-1": 24 }}
      now={new Date("2026-12-16T23:00:00Z")}
      series={[
        snap("tiktok_videos_count", 0, "measured", "2026-12-15T08:00:00Z"),
        snap("tiktok_plays_sum", 2194905, "partial", "2026-12-16T22:00:00Z"),
      ]}
    />,
  );
  expect(screen.getByText("0 count")).toBeTruthy(); // measured zero stays 0
  expect(screen.getByText(/Stale · 39h/)).toBeTruthy();
  expect(screen.getByText("Partial")).toBeTruthy();
  expect(screen.getByText("Measured")).toBeTruthy();
});
