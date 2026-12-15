import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("./actions", () => ({ createEntity: vi.fn() }));
import { AddEntityForm } from "./AddEntityForm";

describe("AddEntityForm", () => {
  it("shows a duplicate conflict with a link to the existing entity", async () => {
    const action = vi.fn(async () => ({
      ok: false as const,
      code: "conflict",
      message: "Duplicate catalog entry",
      details: [{ field: "canonical_name", issue: "duplicate", matches: ["existing-id"] }],
    }));
    render(<AddEntityForm action={action} />);
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Undercover" } });
    fireEvent.click(screen.getByRole("button", { name: "Add entity" }));

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Already in the catalog");
    expect(screen.getByRole("link", { name: "View existing" }).getAttribute("href")).toBe("/catalog/existing-id");
    expect(action).toHaveBeenCalledOnce();
  });
});
