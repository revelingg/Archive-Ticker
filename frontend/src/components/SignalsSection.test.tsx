import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Series } from "@/lib/trends";
import { SignalsSection } from "./SignalsSection";

const snap: Series = {
  source: { id: "src-1", name: "apify_tiktok" },
  metric_name: "tiktok_videos_count",
  signal_family: "video_attention",
  unit: "count",
  geography: null,
  language: null,
  methodology_version: "v0",
  window_seconds: null,
  points: [
    { measured_at: "2026-12-15T08:00:00Z", value: 0, quality_status: "measured", value_nature: "sampled", collected_at: "2026-12-15T08:00:00Z" },
  ],
};
const now = new Date("2026-12-16T23:00:00Z");
const retryHref = "/index/abc?period=30d";

describe("SignalsSection", () => {
  it("when only the sources read fails, keeps observations, marks freshness unknown and offers a period-preserving retry", () => {
    render(
      <SignalsSection
        series={{ ok: true, data: [snap] }}
        cadence={{ ok: false, message: "The backend is unreachable." }}
        retryHref={retryHref}
        now={now}
      />,
    );
    expect(screen.getByRole("alert").textContent).toContain("Freshness unavailable");
    expect(screen.getByRole("link", { name: "Retry" }).getAttribute("href")).toBe(retryHref);
    expect(screen.getByText("0 count")).toBeTruthy(); // observation still shown
    expect(screen.getByText(/Freshness unknown · 39h ago/)).toBeTruthy();
    expect(screen.queryByText(/Stale ·/)).toBeNull(); // no stale marker is guessed
  });

  it("with cadences loaded, an overdue point is marked stale and no freshness error shows", () => {
    render(
      <SignalsSection series={{ ok: true, data: [snap] }} cadence={{ ok: true, data: { "src-1": 24 } }} retryHref={retryHref} now={now} />,
    );
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByText(/Stale · 39h/)).toBeTruthy();
  });

  it("a successful null cadence is not an error and not stale", () => {
    render(
      <SignalsSection series={{ ok: true, data: [snap] }} cadence={{ ok: true, data: { "src-1": null } }} retryHref={retryHref} now={now} />,
    );
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByText(/39h ago/)).toBeTruthy();
    expect(screen.queryByText(/Freshness unknown/)).toBeNull();
  });

  it("an observations failure shows its own error with the same retry", () => {
    render(<SignalsSection series={{ ok: false, message: "boom" }} cadence={{ ok: true, data: {} }} retryHref={retryHref} />);
    expect(screen.getByRole("link", { name: "Retry" }).getAttribute("href")).toBe(retryHref);
  });
});
