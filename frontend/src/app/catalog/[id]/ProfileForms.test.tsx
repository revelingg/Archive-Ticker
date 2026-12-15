import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("../actions", () => ({ addAlias: vi.fn(), addKeyword: vi.fn(), setMonitoring: vi.fn() }));
import { AddAliasForm, AddKeywordForm } from "./ProfileForms";

const conflict = (matches: string[]) =>
  vi.fn(async () => ({ ok: false as const, code: "conflict", message: "Duplicate", details: [{ field: "alias", issue: "duplicate", matches }] }));

async function submit(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  return screen.findByRole("alert");
}

describe("alias conflicts", () => {
  it("links a match on a different entity", async () => {
    render(<AddAliasForm entityId="self" action={conflict(["other-id"])} />);
    const alert = await submit("New alias", "Number Nine");
    expect(alert.textContent).toContain("on this or another entity");
    expect(screen.getByRole("link", { name: "View match" }).getAttribute("href")).toBe("/catalog/other-id");
  });

  it("does not claim another entity when the match is this one", async () => {
    render(<AddAliasForm entityId="self" action={conflict(["self"])} />);
    const alert = await submit("New alias", "existing alias");
    expect(alert.textContent).not.toContain("belongs to another entity");
    expect(screen.getByRole("link", { name: "View match" }).getAttribute("href")).toBe("/catalog/self");
  });
});

describe("keyword conflicts", () => {
  it("never links keyword IDs as entity profiles", async () => {
    render(<AddKeywordForm entityId="self" action={conflict(["keyword-id"])} />);
    const alert = await submit("New keyword", "undercover scab");
    expect(alert.textContent).toContain("already linked");
    expect(screen.queryByRole("link", { name: "View match" })).toBeNull();
  });
});
