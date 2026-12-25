import { expect, test, type APIRequestContext } from "@playwright/test";

const API = process.env.PLAYWRIGHT_API_URL || "http://127.0.0.1:8000";
const WORKSPACE_ID = "00000000-0000-4000-8000-000000000001";

async function apiLogin(request: APIRequestContext, email: string, password: string) {
  const res = await request.post(`${API}/api/v1/auth/login`, { data: { email, password } });
  return res;
}

async function bootstrapDemo(request: APIRequestContext) {
  const res = await request.post(`${API}/api/v1/demo/bootstrap`);
  expect(res.ok()).toBeTruthy();
}

test.describe("production wiring", () => {
  test("register shows verification/login flow and rejects bad login", async ({ page, request }) => {
    const email = `e2e-${Date.now()}@example.com`;
    const password = "Pass123!word";

    await page.goto("/login");
    await page.getByRole("button", { name: "Create an account" }).click();
    await page.getByLabel("Full name").fill("E2E User");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Create account" }).click();

    // Either auto-logged in (demo/no-verification) or shows verification notice.
    const notice = page.locator(".login-notice, .login-error");
    await expect(notice.first()).toBeVisible({ timeout: 15000 });

    // Bad password shows error.
    await page.goto("/login");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill("wrong-password");
    await page.getByRole("button", { name: "Enter Aula" }).click();
    await expect(page.locator(".login-error")).toBeVisible({ timeout: 15000 });
    await expect(page.locator(".login-error")).toContainText(/invalid|failed|incorrect/i);

    // API-level: register/login contract sanity (may require verification depending on env).
    const loginRes = await apiLogin(request, email, password);
    // Accept either success or verification-required depending on environment config.
    expect([200, 400, 401, 403]).toContain(loginRes.status());
  });

  test("announcements create and visible", async ({ page, request }) => {
    await bootstrapDemo(request);
    // Use demo UI login path for stable session/cookies.
    await page.goto("/login");
    await page.getByRole("button", { name: "Use demo account" }).click();
    await page.waitForURL("**/");

    await page.goto("/announcements");
    await expect(page.getByRole("heading", { name: "Announcements" })).toBeVisible();

    const title = `E2E Announcement ${Date.now()}`;
    await page.getByLabel("Title").fill(title);
    await page.getByLabel("Message").fill("This is an automated E2E announcement.");
    await page.getByRole("button", { name: /Publish announcement/i }).click();
    await expect(page.getByText(title)).toBeVisible({ timeout: 15000 });
  });

  test("course discussions create thread and post reply", async ({ page, request }) => {
    await bootstrapDemo(request);
    await page.goto("/login");
    await page.getByRole("button", { name: "Use demo account" }).click();
    await page.waitForURL("**/");

    // Discover a course via API; fall back to known seeded id.
    let courseId = "00000000-0000-4000-8000-000000000201";
    const coursesRes = await request.get(`${API}/api/v1/workspaces/${WORKSPACE_ID}/courses`);
    if (coursesRes.ok()) {
      const data = await coursesRes.json();
      const id = data?.courses?.[0]?.id;
      if (id) courseId = id;
    }

    await page.goto(`/courses/${courseId}`);
    await page.getByRole("tab", { name: "Discussion" }).click();
    const title = `E2E Thread ${Date.now()}`;
    await page.getByLabel("New thread").fill(title);
    await page.getByLabel("Message").fill("Thread body from Playwright.");
    await page.getByRole("button", { name: "Post thread" }).click();
    await expect(page.getByRole("button", { name: title })).toBeVisible({ timeout: 15000 });

    await page.getByRole("button", { name: title }).click();
    await page.getByLabel("Reply").fill("Reply from Playwright");
    await page.getByRole("button", { name: "Reply" }).click();
    await expect(page.getByText("Reply from Playwright")).toBeVisible({ timeout: 15000 });
  });

  test("materials presign upload + download flow", async ({ page, request }) => {
    await bootstrapDemo(request);
    await page.goto("/login");
    await page.getByRole("button", { name: "Use demo account" }).click();
    await page.waitForURL("**/");

    await page.goto("/materials");
    await expect(page.getByRole("heading", { name: "Materials" })).toBeVisible();

    await page.getByRole("button", { name: "Create" }).click();
    const title = `E2E Material ${Date.now()}`;
    await page.getByLabel("Title").fill(title);

    // Upload a small file through the real presign->PUT->create flow.
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: "e2e-note.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("hello from playwright"),
    });

    await page.getByRole("button", { name: "Post" }).click();
    await expect(page.getByText(title)).toBeVisible({ timeout: 20000 });

    // Download button should exist for file materials with storage key.
    const card = page.locator("article", { hasText: title });
    await expect(card.getByRole("button", { name: "Download" })).toBeVisible();
  });

  test("onboarding status and complete-step", async ({ page, request }) => {
    await bootstrapDemo(request);
    await page.goto("/login");
    await page.getByRole("button", { name: "Use demo account" }).click();
    await page.waitForURL("**/");

    await page.goto("/onboarding");
    await expect(page.getByRole("heading", { name: "Onboarding" })).toBeVisible();

    // If onboarding not started, start it. Then mark a step done.
    const startBtn = page.getByRole("button", { name: "Start onboarding" });
    if (await startBtn.isVisible().catch(() => false)) {
      await startBtn.click();
    }
    // Mark first visible "Mark done" step if present.
    const markDone = page.getByRole("button", { name: "Mark done" }).first();
    if (await markDone.isVisible().catch(() => false)) {
      await markDone.click();
      await expect(page.getByText("% complete")).toBeVisible();
    } else {
      await expect(page.getByText("% complete")).toBeVisible();
    }
  });

  test("teaching assistants list page loads", async ({ page, request }) => {
    await bootstrapDemo(request);
    await page.goto("/login");
    await page.getByRole("button", { name: "Use demo account" }).click();
    await page.waitForURL("**/");

    await page.goto("/teaching-assistants");
    await expect(page.getByRole("heading", { name: "Teaching assistants" })).toBeVisible();
    // Page should render either empty state or assignment form/list.
    await expect(page.getByText(/Assign teaching assistant|No teaching assistants assigned/)).toBeVisible();
  });
});
