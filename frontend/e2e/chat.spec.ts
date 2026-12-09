import { expect, test } from "@playwright/test";

test.describe("Chat gate", () => {
  test("unauthenticated visit does not require a model key", async ({ page }) => {
    await page.goto("/en/chat");
    await expect(page).toHaveURL(/login/);
  });
});
