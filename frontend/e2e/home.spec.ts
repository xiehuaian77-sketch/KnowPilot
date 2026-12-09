import { expect, test } from "@playwright/test";

test.describe("Home", () => {
  test("shows KnowPilot in English", async ({ page }) => {
    await page.goto("/en");
    await expect(page).toHaveTitle(/KnowPilot/i);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByRole("link", { name: /sign in/i }).first()).toBeVisible();
    await expect(page.getByRole("main")).toBeVisible();
  });

  test("shows the Chinese default copy", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toContainText(/文档|知识/);
    await expect(page.getByRole("link", { name: "登录" }).first()).toBeVisible();
  });
});
