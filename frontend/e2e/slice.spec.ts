import { expect, test } from "@playwright/test";

// M5 slice acceptance (FE-004 §1) against the live API; asserts structure, not data volume.

test("index lists trends; sorting and filtering are URL-driven and survive reload", async ({ page }) => {
  await page.goto("/index");
  const table = page.getByRole("table", { name: /Trends, ranked/ });
  await expect(table).toBeVisible();
  await expect(table.getByRole("columnheader", { name: /Vel/ })).toHaveAttribute("aria-sort", "descending");

  await table.getByRole("link", { name: "Conf" }).click();
  await expect(page).toHaveURL(/sort=-confidence/);
  await page.reload();
  await expect(page.getByRole("columnheader", { name: /Conf/ })).toHaveAttribute("aria-sort", "descending");

  await page.goto("/index?label=fading&band=high");
  await expect(page.getByLabel("Label")).toHaveValue("fading");
  await expect(page.getByText("No results match these filters.")).toBeVisible();
  await page.getByRole("link", { name: "Clear" }).click();
  await expect(page).toHaveURL(/\/index$/);
});

test("dossier shows scores, summary, method, signal charts and evidence", async ({ page }) => {
  await page.goto("/index");
  await page.getByRole("table").getByRole("rowheader").first().getByRole("link").click();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  for (const name of ["Summary", "Method", "Signals", "Evidence", "Related"]) {
    await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
  }
  await expect(page.getByText("Missing", { exact: true })).toBeVisible();
  await expect(page.getByRole("figure").first()).toBeVisible();

  await page.getByRole("navigation", { name: "Chart period" }).getByRole("link", { name: "30d" }).click();
  await expect(page).toHaveURL(/period=30d/);
  await expect(page.getByRole("link", { name: "30d" })).toHaveAttribute("aria-current", "page");
});

test("unknown or malformed entity ids show the not-found page", async ({ page }) => {
  await page.goto("/index/00000000-0000-0000-0000-000000000000");
  await expect(page.getByRole("heading", { name: "No such entity" })).toBeVisible();
  await page.goto("/index/not-a-uuid");
  await expect(page.getByRole("heading", { name: "No such entity" })).toBeVisible();
});

test("briefing shows the lead, what's moving now and source freshness", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /^Lead/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What's moving now" })).toBeVisible();
  for (const group of ["Buy or source", "Watch", "Peaking or fading"]) {
    await expect(page.getByRole("region", { name: group })).toBeVisible();
  }
  await expect(page.getByRole("heading", { name: "Sources" })).toBeVisible();
  await expect(page.getByText(/Data as of|No data collected yet/)).toBeVisible();
  await expect(page.getByRole("link", { name: "Briefing" })).toHaveAttribute("aria-current", "page");
});

test("sources page shows approval, health and last run for every source", async ({ page }) => {
  await page.goto("/sources");
  const table = page.getByRole("table", { name: "Data sources and their health" });
  await expect(table).toBeVisible();
  await expect(table.getByRole("rowheader").first()).toBeVisible();
  await expect(table.getByRole("columnheader", { name: "Health" })).toBeVisible();
});

test("keyboard reaches nav, sort controls and filters", async ({ page }) => {
  await page.goto("/index");
  await expect(page.getByRole("table")).toBeVisible(); // wait for the streamed table before tabbing
  const reached = new Set<string>();
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press("Tab");
    reached.add((await page.evaluate(() => document.activeElement?.textContent?.trim() ?? "")) || "");
  }
  for (const want of ["Index", "Sources", "Filter", "Vel"]) {
    expect([...reached].some((t) => t.startsWith(want))).toBe(true);
  }
});

// Needs a second UI instance whose API_BASE_URL points at a closed port (see FE-004 report).
const down = process.env.E2E_DOWN_BASE_URL;
test("with the backend unreachable, every page shows a named error instead of crashing", async ({ page }) => {
  test.skip(!down, "set E2E_DOWN_BASE_URL to a UI instance with no backend");
  for (const path of ["/", "/index", "/index/00000000-0000-0000-0000-000000000000", "/sources"]) {
    await page.goto(`${down}${path}`);
    await expect(page.getByRole("alert").first()).toContainText("backend is unreachable");
    await expect(page.getByText("Backend unreachable")).toBeVisible();
  }
  // Retry keeps the failed view: the Dossier period and the Index filters, sort and page.
  await page.goto(`${down}/index/00000000-0000-0000-0000-000000000000?period=30d`);
  await expect(page.getByRole("link", { name: "Retry" }).first()).toHaveAttribute("href", /period=30d/);
  await page.goto(`${down}/index?sort=-confidence&label=rising&cursor=c2`);
  await expect(page.getByRole("link", { name: "Retry" })).toHaveAttribute(
    "href",
    "/index?sort=-confidence&label=rising&cursor=c2",
  );
});
