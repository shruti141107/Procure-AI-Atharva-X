import { expect, test } from "@playwright/test";

test("landing, login, dashboard, and key modules load cleanly", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Intelligent Procurement.")).toBeVisible();
  await page.getByRole("link", { name: "Explore Demo" }).click();
  await expect(page).toHaveURL(/\/login/);
  await page.getByRole("button", { name: /Sign In to Control Center/i }).click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 });
  await expect(page.getByText("Procurement Control Center")).toBeVisible();
  await page.goto("/vendor-ranking");
  await expect(page.getByText("Explainable Vendor Ranking")).toBeVisible();
  await page.goto("/commercial-comparison");
  await expect(page.getByText("Commercial Comparative Statement")).toBeVisible();
  await page.goto("/extraction");
  await expect(page.getByText("AI Document Extraction")).toBeVisible();
});
