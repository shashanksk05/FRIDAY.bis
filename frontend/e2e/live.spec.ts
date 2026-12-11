// Live end-to-end: the real Docker stack (nginx → FastAPI → Neo4j → Gemini). Structure only, never pixels.
// Five questions, spaced to stay under the 4-per-minute limit (D-85). Run: npm run e2e:live
import { expect, test, type Page } from "@playwright/test";

test.describe.configure({ mode: "serial", timeout: 240_000 });

const GAP = 16_000; // between questions, for the rate limit

async function askAndWait(page: Page, q: string) {
  const before = await page.getByTestId("verdict-card").count();
  await page.getByLabel("Your question").fill(q);
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(page.getByText(q).first()).toBeVisible(); // the typed words show while waiting
  await expect(page.getByTestId("verdict-card")).toHaveCount(before + 1, { timeout: 110_000 });
  return page.getByTestId("verdict-card").nth(before);
}

test("questions, a follow-up and an off-topic one, through the real stack", async ({ page, request }) => {
  await expect
    .poll(async () => (await (await request.get("/api/health")).json()).ok, { timeout: 120_000, intervals: [3000] })
    .toBe(true);

  await page.goto("/");
  await expect(page.getByText("Unravelling BIS")).toBeVisible();

  // the stream through nginx is not buffered: events arrive spread over time, not all at the end
  const times = await page.evaluate(async () => {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: "What is the minimum elongation of Fe 500D TMT bars?" }),
    });
    const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
    const t0 = performance.now();
    const seen: number[] = [];
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      for (const _ of value.matchAll(/^event: /gm)) seen.push(performance.now() - t0);
    }
    return seen;
  });
  expect(times.length).toBeGreaterThan(3);
  expect(times[times.length - 1] - times[0], "events should arrive spread over time (no proxy buffering)").toBeGreaterThan(1000);

  // 1. gold
  await page.waitForTimeout(GAP);
  const c1 = await askAndWait(page, "Is hallmarking compulsory for 1 gram gold earrings?");
  await expect(c1).toHaveAttribute("data-status", /answered|couldnt_confirm/);

  // 2. follow-up in the same conversation, below the first
  await page.waitForTimeout(GAP);
  const c2 = await askAndWait(page, "What about 22 karat jewellery?");
  await expect(c2).toContainText("Q2");

  // 3. steel
  await page.waitForTimeout(GAP);
  const c3 = await askAndWait(page, "What is the minimum yield strength of Fe 500D TMT bars?");
  await expect(c3).toHaveAttribute("data-status", "answered");
  await expect(c3).toContainText("500");
  await expect(page.getByRole("tab", { name: /New answer graph ready/ })).toBeVisible();

  // 4. off-topic → refused
  await page.waitForTimeout(GAP);
  const c4 = await askAndWait(page, "What is the best cricket bat to buy?");
  await expect(c4).toHaveAttribute("data-status", "refused");

  // the thread keeps every answer in order; no retrieval steps, no side source panel
  await expect(page.getByTestId("verdict-card")).toHaveCount(4);
  await expect(page.getByRole("complementary", { name: "Source details" })).toHaveCount(0);

  // the graph tab: the conversation with its questions tagged
  await page.getByRole("tab", { name: /Knowledge Graph/ }).click();
  await page.getByRole("radio", { name: "Conversation" }).click();
  await expect(page.locator(".react-flow__node").first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Q2", exact: true })).toBeVisible();
  await page.getByRole("radio", { name: "All standards" }).click();
  await expect(page.locator(".react-flow__node").nth(100)).toBeAttached();

  // the logo goes home and keeps the conversation
  await page.getByRole("button", { name: "FRIDAY home" }).click();
  await expect(page.getByRole("button", { name: /Back to your conversation/ })).toBeVisible();

  // history lists the server's (redacted) questions
  await page.getByRole("button", { name: /History/ }).click();
  await expect(page.getByRole("dialog").getByText("Q4")).toBeVisible();
});
