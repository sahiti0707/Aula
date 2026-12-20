import { expect, test } from "@playwright/test";

test("student dashboard and primary navigation render", async ({ page }, testInfo) => {
  await page.goto("/login");
  await page.fill('input[type="email"]', "dev.m@student.northstar.edu");
  await page.fill('input[type="password"]', "demo1234");
  await page.click("button[type='submit']");
  await page.waitForLoadState("networkidle");
  await expect(page.getByRole("heading", { name: "Good morning, Dev." })).toBeVisible();
  await expect(page.getByText("Continue where you left off")).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("student-dashboard.png"), fullPage: true });
  await page.getByRole("link", { name: "My courses" }).first().click();
  await expect(page).toHaveURL(/\/courses$/);
  await expect(page.getByRole("heading", { name: "My courses", exact: true })).toBeVisible();
  await expect(page.getByText("Human–Computer Interaction").first()).toBeVisible();
});

test("faculty role preview exposes teaching workflows", async ({ page }) => {
  await page.goto("/login");
  await page.fill('input[type="email"]', "maya@northstar.edu");
  await page.fill('input[type="password"]', "demo1234");
  await page.click("button[type='submit']");
  await page.waitForLoadState("networkidle");
  await expect(page.getByRole("heading", { name: "Good morning, Dr. Kapoor." })).toBeVisible();
  await expect(page.getByText("Learner engagement")).toBeVisible();
  await page.getByRole("link", { name: "Gradebook" }).first().click();
  await expect(page.getByRole("heading", { name: "Gradebook", exact: true })).toBeVisible();
  await expect(page.getByText("Class average")).toBeVisible();
});

test("lesson completion advances progress and opens the next lesson", async ({ page }) => {
  await page.goto("/courses/course-hci/learn/hci-l7");
  await expect(page.getByRole("heading", { name: "From insights to design principles", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Complete & continue" }).click();
  await expect(page).toHaveURL(/hci-l8$/);
  await expect(page.getByRole("heading", { name: "Research synthesis worksheet", level: 1 })).toBeVisible();
});

test("timed assessment starts and autosaves an answer", async ({ page }) => {
  await page.goto("/assessments/assessment-hci/take");
  await page.waitForLoadState("networkidle");
  await expect(page.getByRole("heading", { name: "Interaction design principles", exact: true })).toBeVisible();
  await page.locator('input[type="checkbox"]').first().check();
  await page.getByRole("button", { name: "Start assessment" }).click();
  await expect(page.getByText("Question 1 of 5")).toBeVisible();
  await page.getByText("The interface behaves consistently with the user's expectations").click();
  await expect(page.getByText("All changes saved")).toBeVisible();
  await page.getByRole("button", { name: "Save & next" }).click();
  await expect(page.getByText("Question 2 of 5")).toBeVisible();
});
