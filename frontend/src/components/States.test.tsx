import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EmptyState, Missing } from "./States";

describe("States", () => {
  it("distinguishes empty reasons", () => {
    render(<EmptyState reason="no_match" />);
    expect(screen.getByRole("status").textContent).toContain("No results match these filters.");
  });

  it("renders missing values as a dash with a reason, never 0", () => {
    const { container } = render(<Missing reason="Insufficient data" />);
    expect(container.textContent).toBe("—Insufficient data");
    expect(container.textContent).not.toContain("0");
  });
});
