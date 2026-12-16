import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { SourceStatus } from "@/lib/trends";
import { EvidenceList } from "./Evidence";
import { SourceTable } from "./SourceTable";
import { FreshnessTag, ScoreCluster } from "./TrendBits";

const source = (over: Partial<SourceStatus>): SourceStatus => ({
  id: "1",
  name: "apify_tiktok",
  provider_type: "apify",
  approval_status: "approved",
  enabled: true,
  health: "healthy",
  last_success_at: null,
  last_run: null,
  freshness: { last_collected_at: null, expected_cadence_hours: 168, is_stale: null },
  ...over,
});

describe("SourceTable", () => {
  it("names a failed source and shows its sanitized error, without colour alone", () => {
    render(
      <SourceTable
        sources={[
          source({
            health: "failed",
            last_run: { status: "failed", started_at: "2026-12-15T08:00:00Z", finished_at: null, error_summary: "Actor timed out" },
          }),
        ]}
      />,
    );
    expect(screen.getAllByText("Failed")).toHaveLength(2); // health tag and last-run status
    expect(screen.getByText("Actor timed out")).toBeTruthy();
    expect(screen.getByText("Never")).toBeTruthy();
  });
  it("shows a source pending approval as such", () => {
    render(<SourceTable sources={[source({ approval_status: "pending", enabled: false, health: "pending_approval" })]} />);
    expect(screen.getByText("Pending approval")).toBeTruthy();
    expect(screen.getByText("No runs yet")).toBeTruthy();
  });
});

describe("FreshnessTag", () => {
  it("shows the word Stale and the age for stale data", () => {
    render(
      <FreshnessTag
        freshness={{ last_collected_at: "2026-12-15T06:00:00Z", expected_cadence_hours: 24, is_stale: true }}
        now={new Date("2026-12-16T12:00:00Z")}
      />,
    );
    expect(screen.getByText(/Stale · 30h/)).toBeTruthy();
  });
});

describe("ScoreCluster", () => {
  it("renders missing scores as dashes with a reason, never 0", () => {
    render(
      <ScoreCluster
        popularityReason="insufficient_peers"
        scores={{
          change_14d: null,
          seasonal_context: null,
          popularity: null,
          velocity: 0,
          acceleration: null,
          confidence: null,
          confidence_band: null,
          label: "insufficient_data",
          window_start: "2026-12-01T00:00:00Z",
          window_end: "2026-12-15T00:00:00Z",
          calculated_at: "2026-12-15T00:00:00Z",
          score_version: "v0",
          missing_signals: [],
        }}
      />,
    );
    expect(screen.getByText("0")).toBeTruthy(); // measured zero velocity
    expect(screen.getAllByText("Not enough comparable entities yet").length).toBe(1);
    expect(screen.getAllByText("—").length).toBeGreaterThanOrEqual(3);
    expect(screen.getByText("Insufficient data", { selector: "span.label" })).toBeTruthy();
  });
  it("says when nothing has been scored", () => {
    render(<ScoreCluster scores={null} />);
    expect(screen.getByText(/No score yet/)).toBeTruthy();
  });
});

describe("EvidenceList", () => {
  it("withholds excerpts by policy and labels missing links", () => {
    render(
      <EvidenceList
        items={[
          {
            source: { id: "s", name: "apify_instagram" },
            title: null,
            excerpt: null,
            excerpt_withheld: true,
            url: null,
            published_at: null,
            collected_at: "2026-12-15T08:00:00Z",
            match_confidence: null,
          },
        ]}
      />,
    );
    expect(screen.getByText(/Excerpt withheld/)).toBeTruthy();
    expect(screen.getByText("Link unavailable")).toBeTruthy();
  });
});
