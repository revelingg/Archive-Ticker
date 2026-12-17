import { expect, test } from "@playwright/test";

// Board iteration acceptance (FE-005, D-016) against the live API; asserts structure, not data volume.

test("board shows every tracked item ranked, with names linking to the detail page", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Local MVP")).toHaveCount(0);
  await expect(page.getByText(/Data as of/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "What's trending" })).toBeVisible();
  const board = page.getByRole("table", { name: /Every tracked item/ });
  await expect(board.getByRole("rowheader").first()).toBeVisible();
  await expect(page.getByRole("link", { name: /Read dossier/ })).toHaveCount(0);
  await board.getByRole("rowheader").first().getByRole("link").click();
  await expect(page.getByRole("heading", { name: "Why it's trending" })).toBeVisible();
});

test("no page shows providers, APIs or the sources page (D-016)", async ({ page }) => {
  for (const path of ["/", "/index"]) {
    await page.goto(path);
    await expect(page.getByRole("table").first()).toBeVisible();
    expect(await page.locator("body").innerText()).not.toMatch(/apify|google_trends|instagram_|tiktok_/i);
  }
  await page.goto("/");
  await page.getByRole("table").getByRole("rowheader").first().getByRole("link").click();
  await expect(page.getByRole("heading", { name: "Why it's trending" })).toBeVisible();
  expect(await page.locator("body").innerText()).not.toMatch(/apify|_count|_sum|insufficient_/i);
  await expect(page.getByRole("navigation", { name: "Primary" }).getByRole("link", { name: "Sources" })).toHaveCount(0);
  const res = await page.goto("/sources");
  expect(res?.status()).toBe(404);
});

test("detail page explains the trend and its search chart switches with each range", async ({ page }) => {
  // Dior Jeans is the known multi-series case (daily month + weekly history); the chart is mandatory.
  await page.goto("/");
  await page.getByRole("table").getByRole("link", { name: "Dior Jeans", exact: true }).click();
  for (const name of ["Why it's trending", "Search history"]) {
    await expect(page.getByRole("heading", { name })).toBeVisible();
  }
  const ranges = page.getByRole("group", { name: "Chart range" });
  await expect(ranges.getByRole("button", { name: "3M" })).toHaveAttribute("aria-pressed", "true");
  for (const label of ["2W", "1M", "3M", "1Y", "All"]) await expect(ranges.getByRole("button", { name: label })).toBeVisible();
  const chart = page.locator("[data-range]");
  await ranges.getByRole("button", { name: "1M" }).click();
  await expect(chart).toHaveAttribute("data-range", "1m");
  const short = Number((await chart.getAttribute("aria-label"))!.match(/(\d+) points/)![1]);
  await ranges.getByRole("button", { name: "All" }).click();
  await expect(chart).toHaveAttribute("data-range", "all");
  const all = Number((await chart.getAttribute("aria-label"))!.match(/(\d+) points/)![1]);
  expect(short).toBeGreaterThan(1);
  expect(all).toBeGreaterThan(short);
  await expect(page.getByRole("navigation", { name: "Chart period" })).toHaveCount(0);
});

test("index sorting and filtering are URL-driven and survive reload", async ({ page }) => {
  await page.goto("/index");
  const table = page.getByRole("table", { name: /Trends, ranked/ });
  await expect(table.getByRole("columnheader", { name: /Momentum/ })).toHaveAttribute("aria-sort", "descending");
  await table.getByRole("link", { name: "Confidence" }).click();
  await expect(page).toHaveURL(/sort=-confidence/);
  await page.reload();
  await expect(page.getByRole("columnheader", { name: /Confidence/ })).toHaveAttribute("aria-sort", "descending");

  await page.goto("/index?label=fading&band=high");
  await expect(page.locator('select[name="label"]')).toHaveValue("fading");
  await expect(page.getByText("No results match these filters.")).toBeVisible();
  await page.getByRole("link", { name: "Clear" }).click();
  await expect(page).toHaveURL(/\/index$/);
});

test("unknown or malformed ids show the not-found page", async ({ page }) => {
  await page.goto("/index/00000000-0000-0000-0000-000000000000");
  await expect(page.getByRole("heading", { name: "No such entity" })).toBeVisible();
  await page.goto("/index/not-a-uuid");
  await expect(page.getByRole("heading", { name: "No such entity" })).toBeVisible();
});

test("keyboard reaches nav, sort controls and filters", async ({ page }) => {
  await page.goto("/index");
  await expect(page.getByRole("table")).toBeVisible(); // wait for the streamed table before tabbing
  const reached = new Set<string>();
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press("Tab");
    reached.add((await page.evaluate(() => document.activeElement?.textContent?.trim() ?? "")) || "");
  }
  for (const want of ["Board", "Index", "Filter", "Momentum"]) {
    expect([...reached].some((t) => t.startsWith(want))).toBe(true);
  }
});

// Needs a second UI instance whose API_BASE_URL points at a closed port (frontend/README.md).
const down = process.env.E2E_DOWN_BASE_URL;
test("with the backend unreachable, pages show a named error with a retry that keeps the view", async ({ page }) => {
  test.skip(!down, "set E2E_DOWN_BASE_URL to a UI instance with no backend");
  for (const path of ["/", "/index", "/index/00000000-0000-0000-0000-000000000000"]) {
    await page.goto(`${down}${path}`);
    await expect(page.getByRole("alert").first()).toContainText("backend is unreachable");
    await expect(page.getByText("Backend unreachable")).toBeVisible();
  }
  await page.goto(`${down}/index?sort=-confidence&label=rising&cursor=c2`);
  await expect(page.getByRole("link", { name: "Retry" })).toHaveAttribute("href", "/index?sort=-confidence&label=rising&cursor=c2");
});
