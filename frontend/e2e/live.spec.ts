// Live end-to-end: the real Docker stack (nginx → FastAPI → Neo4j → Gemini). Structure only, never pixels.
// Four questions, spaced to stay under the 4-per-minute limit (D-85). Run: npm run e2e:live
import { expect, test } from "@playwright/test";

test.describe.configure({ mode: "serial", timeout: 150_000 });

test("cement, steel and gold questions, a follow-up and an off-topic one, through the real stack", async ({ page, request }) => {
  // backend ready?
  await expect
    .poll(async () => (await (await request.get("/api/health")).json()).ok, { timeout: 120_000, intervals: [3000] })
    .toBe(true);

  await page.goto("/");
  await expect(page.getByText("Unravelling BIS")).toBeVisible();

  const askAndWait = async (q: string) => {
    await page.getByLabel("Your question").fill(q);
    await page.getByRole("button", { name: "Send question" }).click();
    const times: number[] = [];
    const t0 = Date.now();
    let last = 0;
    while (Date.now() - t0 < 110_000) {
      const n = await page.locator("section[aria-labelledby=working-title] li .lucide-check").count().catch(() => 0);
      if (n > last) {
        times.push(Date.now() - t0);
        last = n;
      }
      if (await page.getByTestId("verdict-card").first().isVisible().catch(() => false)) {
        if (!(await page.locator("section[aria-labelledby=working-title]").isVisible().catch(() => false))) break;
      }
      await page.waitForTimeout(150);
    }
    return times;
  };

  // 1. gold
  const t1 = await askAndWait("Is hallmarking compulsory for 1 gram gold earrings?");
  const card1 = page.getByTestId("verdict-card").first();
  await expect(card1).toBeVisible();
  await expect(card1).toHaveAttribute("data-status", /answered|couldnt_confirm/);
  expect(t1.length, "steps should appear one by one while the answer runs").toBeGreaterThan(1);
  expect(t1[t1.length - 1] - t1[0], "steps should arrive spread over time (no proxy buffering)").toBeGreaterThan(500);

  // 2. follow-up in the same session
  await page.waitForTimeout(16_000);
  await askAndWait("What about 22 karat jewellery?");
  await expect(page.getByTestId("verdict-card").first()).toContainText("Q2");

  // 3. steel
  await page.waitForTimeout(16_000);
  await askAndWait("What is the minimum yield strength of Fe 500D TMT bars?");
  const card3 = page.getByTestId("verdict-card").first();
  await expect(card3).toHaveAttribute("data-status", "answered");
  await expect(card3).toContainText("500");
  await expect(page.getByRole("tab", { name: /New answer graph ready/ })).toBeVisible();

  // 4. off-topic → refused, no graph
  await page.waitForTimeout(16_000);
  await askAndWait("What is the best cricket bat to buy?");
  await expect(page.getByTestId("verdict-card").first()).toHaveAttribute("data-status", "refused");

  // the graph tab: this answer and the conversation (questions tagged)
  await page.getByRole("tab", { name: /Knowledge Graph/ }).click();
  await page.getByRole("radio", { name: "Conversation" }).click();
  await expect(page.locator(".react-flow__node").first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Q1" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Q3" })).toBeVisible();
  await page.getByRole("radio", { name: "All standards" }).click();
  await expect(page.locator(".react-flow__node").nth(100)).toBeAttached();

  // history shows the server's (redacted) questions
  await page.getByRole("button", { name: /History/ }).click();
  await expect(page.getByRole("dialog").getByText("Q4")).toBeVisible();
});
