import { expect, test } from "@playwright/test";

// M2 acceptance (ROADMAP.md): create, add keyword to seeded Undercover, duplicate 409.
const unique = `E2E Test Label ${Date.now()}`;

test("create a new entity with an alias and a keyword", async ({ page }) => {
  await page.goto("/catalog");
  await page.getByLabel("Name", { exact: true }).fill(unique);
  await page.getByLabel("Aliases (comma-separated)").fill(`${unique} Alias`);
  await page.getByLabel("Seed keywords (comma-separated)").fill(`${unique.toLowerCase()} jacket`);
  await page.getByRole("button", { name: "Add entity" }).click();
  await page.getByRole("link", { name: "Open profile" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(unique);
  await expect(page.getByText(`${unique} Alias`)).toBeVisible();
});

test("re-creating a seeded designer shows the duplicate conflict", async ({ page }) => {
  await page.goto("/catalog");
  await page.getByLabel("Name", { exact: true }).fill("Undercover");
  await page.getByRole("button", { name: "Add entity" }).click();
  await expect(page.getByRole("form", { name: "Add entity" }).getByRole("alert")).toContainText("Already in the catalog");
  await page.getByRole("link", { name: "View existing" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Undercover");
});

test("add a keyword to the seeded Undercover profile", async ({ page }) => {
  await page.goto("/catalog?q=undercover");
  await page.getByRole("link", { name: "Undercover", exact: true }).click();
  const kw = `undercover e2e ${Date.now()}`;
  await page.getByLabel("New keyword").fill(kw);
  await page.getByRole("button", { name: "Add" }).nth(1).click();
  await expect(page.getByText(kw)).toBeVisible();
});
