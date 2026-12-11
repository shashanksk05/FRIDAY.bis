// Every UI state with mocked, recorded backend responses: behaviour checks, a screenshot baseline and a
// WCAG 2.2 AA scan per state. Deterministic, so it runs fully in parallel.
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { cards, mockAskControllable, mockAskRecorded, mockAskStatus, mockReadEndpoints, recordedEvents } from "./mocks.mjs";

async function a11y(page: Page) {
  const r = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .exclude(".react-flow__renderer") // the canvas; its panels and controls are scanned
    .analyze();
  const summary = r.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length}× ${v.nodes[0]?.target.join(" ")}`);
  expect(summary, "accessibility violations").toEqual([]);
}
const ask = async (page: Page, q = "Is Fe 500D better than Fe 550D for a house?") => {
  await page.getByLabel("Your question").fill(q);
  await page.getByRole("button", { name: "Send question" }).click();
};
const shot = async (page: Page, name: string, full = false) => {
  if (full) await page.evaluate(() => window.scrollTo(0, 0));
  await expect(page).toHaveScreenshot(`${name}.png`, { fullPage: full, mask: [page.locator("[data-dynamic]")] });
};

test.describe("Analyze", () => {
  test("opens on the hero with the ask bar and examples inside it", async ({ page }) => {
    await mockReadEndpoints(page);
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "FRIDAY", exact: true })).toBeVisible();
    await expect(page.getByText("Unravelling BIS")).toBeVisible();
    await expect(page.getByText("Ask what you want to understand about BIS.")).toBeVisible();
    const examples = page.getByRole("group", { name: "Example questions" });
    await expect(examples.getByRole("button")).toHaveCount(6);
    // the hero fills the first screen; details start below the fold
    const details = await page.locator("#details").boundingBox();
    expect(details!.y).toBeGreaterThanOrEqual(page.viewportSize()!.height - 1);
    await shot(page, "hero");
    await a11y(page);
  });

  test("the question box grows instead of scrolling", async ({ page }) => {
    await mockReadEndpoints(page);
    await page.goto("/");
    const box = page.getByLabel("Your question");
    const h1 = (await box.boundingBox())!.height;
    await box.fill("Is hallmarking compulsory for gold? ".repeat(12));
    const h2 = (await box.boundingBox())!.height;
    expect(h2).toBeGreaterThan(h1);
    expect(await box.evaluate((el) => el.scrollHeight - el.clientHeight)).toBeLessThanOrEqual(1);
  });

  test("while answering: the typed words, a calm indicator and Stop; no retrieval steps", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskControllable(page);
    await page.goto("/");
    await ask(page, "Is Fe 500D better than Fe 500 for a two-storey house?");
    await page.waitForFunction(() => (window as unknown as { __sse: unknown }).__sse);
    await page.evaluate(() => {
      const s = (window as unknown as { __sse: { push: (e: string, d: unknown) => void } }).__sse;
      s.push("session", { session_id: "a".repeat(32), new: true });
      s.push("queued", {});
    });
    await expect(page.getByText("Another question is being answered. Yours is next.")).toBeVisible();
    await expect(page.getByText("Is Fe 500D better than Fe 500 for a two-storey house?")).toBeVisible(); // owner: show my words
    const steps = recordedEvents("steel-compare").filter(([e]) => e === "step");
    for (const [, d] of steps.slice(0, 4))
      await page.evaluate((ev) => (window as unknown as { __sse: { push: (e: string, d: unknown) => void } }).__sse.push("step", ev), d);
    await expect(page.getByTestId("answering")).toContainText("FRIDAY is finding the answer");
    await expect(page.getByText("Matched IS 1786")).toHaveCount(0); // the process is not shown
    await expect(page.getByText(/Step \d of 9/)).toHaveCount(0);
    await shot(page, "answering");
    await a11y(page);
  });

  test("Stop ends the wait and puts the question back, even for the first question", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskControllable(page);
    await page.goto("/");
    await ask(page, "What is the yield strength of Fe 415?");
    await page.getByTestId("answering").getByRole("button", { name: "Stop" }).click();
    await expect(page.getByTestId("stopped")).toBeVisible();
    await expect(page.getByLabel("Your question")).toHaveValue("What is the yield strength of Fe 415?");
    await expect(page.getByRole("button", { name: "Send question" })).toBeEnabled();
  });

  test("answered card: verdict, why, sources list, trust note, follow-ups; no steps, no side panel", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskRecorded(page, ["steel-compare"]);
    await page.goto("/");
    await ask(page, "My number is 98765 43210, is Fe 500D better?");
    const card = page.getByTestId("verdict-card");
    await expect(card).toHaveAttribute("data-status", "answered");
    await expect(card.getByRole("heading", { level: 2 })).toContainText("Fe 500D");
    await expect(page.getByText("98765")).toHaveCount(0); // after the answer only the server's redacted question shows
    await expect(page.getByLabel("Your question")).toHaveValue("");
    await expect(card.getByText(/Why we're sure · 5 records/)).toBeVisible();
    await expect(card.getByText("IS-1786-2008-A3").first()).toBeVisible();
    await expect(card.getByText(/0\.2 percent proof stress\/yield stress, Min/)).toHaveCount(0); // original_text (D-65)
    await expect(card.getByRole("button", { name: /How we checked/ })).toHaveCount(0);
    await expect(page.getByRole("complementary", { name: "Source details" })).toHaveCount(0);
    await expect(page.getByTestId("trust-note")).toContainText("Not in FRIDAY's data");
    await expect(page.getByTestId("follow-ups").getByRole("button")).not.toHaveCount(0);
    await expect(page.getByRole("tab", { name: /New answer graph ready/ })).toBeVisible();
    await shot(page, "answered", true);
    await a11y(page);
  });

  test("one conversation thread: questions and answers one after the other, oldest first", async ({ page }) => {
    await mockReadEndpoints(page);
    const c = { ...cards()["offtopic"], status: "couldnt_confirm", question_n: 3, question: "Exact chloride limit for every cement?", message: "FRIDAY couldn't confirm an answer to this against its records." };
    await mockAskRecorded(page, ["gold-1g", "offtopic", [["session", { session_id: "a".repeat(32), new: false }], ["card", { card: c }]]]);
    await page.goto("/");
    for (const q of ["a", "b", "c"]) {
      await ask(page, q);
      await expect(page.getByTestId("answering")).toHaveCount(0);
    }
    const cardsOnPage = page.getByTestId("verdict-card");
    await expect(cardsOnPage).toHaveCount(3);
    await expect(cardsOnPage.nth(0)).toHaveAttribute("data-status", "answered");
    await expect(cardsOnPage.nth(1)).toHaveAttribute("data-status", "refused");
    await expect(cardsOnPage.nth(2)).toHaveAttribute("data-status", "couldnt_confirm");
    await expect(page.getByText("Outside what FRIDAY covers")).toBeVisible();
    // the ask bar stays docked at the bottom of the screen
    const bar = (await page.getByLabel("Your question").boundingBox())!;
    expect(bar.y + bar.height).toBeGreaterThan(page.viewportSize()!.height - 120);
    await shot(page, "thread", true);
    await a11y(page);
  });

  test("the FRIDAY logo goes home and keeps the conversation", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskRecorded(page, ["gold-1g", "gold-followup", "steel-compare"]);
    await page.goto("/");
    await ask(page, "a");
    await expect(page.getByTestId("verdict-card")).toHaveCount(1);
    await page.getByRole("tab", { name: /Knowledge Graph/ }).click();
    await page.getByRole("button", { name: "FRIDAY home" }).click();
    await expect(page.getByText("Unravelling BIS")).toBeVisible();
    await expect(page.getByText(/Cement, TMT bars and structural steel, gold hallmarking: answered/)).toHaveCount(0);
    await page.getByRole("button", { name: /Back to your conversation · 1 question/ }).click();
    await expect(page.getByTestId("verdict-card")).toHaveCount(1);
    // asking from home continues the same conversation
    await page.getByRole("button", { name: "FRIDAY home" }).click();
    await ask(page, "b");
    await expect(page.getByTestId("verdict-card")).toHaveCount(2);
  });

  test("429 shows a countdown and blocks sending until it ends", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskStatus(page, 429, { retryAfter: 2, json: { detail: "Too many questions" } });
    await page.goto("/");
    await ask(page, "Is OPC 43 allowed for roofs?");
    await expect(page.getByTestId("rate-limit")).toContainText("0:0");
    await expect(page.getByLabel("Your question")).toHaveValue("Is OPC 43 allowed for roofs?");
    await expect(page.getByRole("button", { name: "Send question" })).toBeDisabled();
    await expect(page.getByTestId("rate-limit")).toHaveCount(0, { timeout: 5000 });
    await expect(page.getByRole("button", { name: "Send question" })).toBeEnabled();
  });

  test("an error event is shown plainly and the question comes back", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskRecorded(page, [[["session", { session_id: "a".repeat(32), new: true }], ["error", { message: "Something went wrong while answering. Please ask again.", detail: "x" }]]]);
    await page.goto("/");
    await ask(page, "Is OPC 43 allowed for roofs?");
    await expect(page.getByTestId("ask-error")).toContainText("Something went wrong");
    await expect(page.getByLabel("Your question")).toHaveValue("Is OPC 43 allowed for roofs?");
  });

  test("an expired session is announced", async ({ page }) => {
    await mockReadEndpoints(page);
    const second = recordedEvents("gold-followup", { sid: "c".repeat(32), isNew: true, n: 1 });
    await mockAskRecorded(page, ["gold-1g", second]);
    await page.goto("/");
    await ask(page, "a");
    await expect(page.getByTestId("verdict-card")).toHaveCount(1);
    await ask(page, "b");
    await expect(page.getByTestId("session-notice")).toContainText("started a new one");
  });

  test("history drawer lists the redacted questions", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskRecorded(page, ["gold-1g", "gold-followup"]);
    await page.goto("/");
    await ask(page, "a");
    await expect(page.getByTestId("verdict-card")).toBeVisible();
    await ask(page, "b");
    await expect(page.getByTestId("verdict-card")).toHaveCount(2);
    await page.getByRole("button", { name: /History/ }).click();
    const dialog = page.getByRole("dialog", { name: "This conversation" });
    await expect(dialog.getByText("Q2")).toBeVisible();
    await expect(dialog.getByText("Is hallmarking compulsory for 1 gram gold earrings?")).toBeVisible();
    await shot(page, "history");
    await a11y(page);
    await page.keyboard.press("Escape");
    await expect(dialog).toHaveCount(0);
  });

  test("startup screen while the backend isn't ready", async ({ page }) => {
    await mockReadEndpoints(page, { healthy: false });
    await page.goto("/");
    await expect(page.getByTestId("starting")).toContainText("FRIDAY is getting ready");
    await shot(page, "starting");
    await a11y(page);
  });
});

test.describe("Knowledge Graph", () => {
  test("overview of all standards, search, node panel and opening a standard", async ({ page }) => {
    await mockReadEndpoints(page);
    await page.goto("/#/graph");
    await expect(page.getByRole("radio", { name: "All standards" })).toHaveAttribute("aria-checked", "true");
    await expect(page.getByRole("radio", { name: "This answer" })).toBeDisabled();
    await expect(page.locator(".react-flow__node").first()).toBeVisible();
    await page.waitForTimeout(300);
    await shot(page, "graph-overview");
    await page.getByLabel("Find a record in this graph").fill("IS 1786");
    await page.getByRole("option").first().click();
    const panel = page.getByRole("complementary", { name: "Record details" });
    await expect(panel.getByRole("heading", { name: "TMT bars / reinforcement steel (sariya)" })).toBeVisible();
    await a11y(page);
    await panel.getByRole("button", { name: /Open its \d+ requirement lines/ }).click();
    await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toContainText("IS 1786:2008");
    await expect(page.getByRole("button", { name: "Open grade Fe 500D" })).toBeVisible();
    await page.getByRole("button", { name: "Open grade Fe 500D" }).click();
    await expect(panel.getByText("Fe 500D (IS 1786)")).toBeVisible();
    await page.waitForTimeout(300);
    await shot(page, "graph-standard");
    await page.getByRole("button", { name: "All standards" }).click();
    await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toHaveCount(0);
  });

  test("this answer: only the answer's records, hover fades the rest, click explains why", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskRecorded(page, ["steel-compare"]);
    await page.goto("/");
    await ask(page);
    await page.getByRole("button", { name: "See this in the graph" }).click();
    await expect(page.getByRole("radio", { name: "This answer" })).toHaveAttribute("aria-checked", "true");
    await expect(page.locator(".react-flow__node")).toHaveCount(7);
    await expect(page.getByRole("tab", { name: /New answer graph ready/ })).toHaveCount(0);
    await page.waitForTimeout(300);
    await shot(page, "graph-answer");
    await page.locator(".react-flow__node", { hasText: "Fe 500D" }).first().click();
    const panel = page.getByRole("complementary", { name: "Record details" });
    await expect(panel.getByText("Why it's in this answer")).toBeVisible();
    await expect(panel.getByText(/score|similarity/i)).toHaveCount(0);
    await a11y(page);
  });

  test("conversation: merged graph with question chips", async ({ page }) => {
    await mockReadEndpoints(page);
    await mockAskRecorded(page, ["gold-1g", "gold-followup", "cement-buy"]);
    await page.goto("/");
    for (const q of ["a", "b", "c"]) {
      await ask(page, q);
      await expect(page.getByTestId("verdict-card").first()).toBeVisible();
    }
    await page.getByRole("tab", { name: /Knowledge Graph/ }).click();
    await page.getByRole("radio", { name: "Conversation" }).click();
    await expect(page.getByRole("button", { name: "Q5", exact: true })).toBeVisible(); // the recorded session had 6 questions
    await page.getByRole("button", { name: "Q2", exact: true }).click();
    await expect(page.getByRole("button", { name: "Q2", exact: true })).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("button", { name: "Back to Q2" })).toBeVisible();
    await page.waitForTimeout(300);
    await shot(page, "graph-conversation");
    await a11y(page);
  });

  test("legend hides a family without moving the rest", async ({ page }) => {
    await mockReadEndpoints(page);
    await page.goto("/#/graph");
    await expect(page.locator(".react-flow__node").first()).toBeVisible();
    const before = await page.locator(".react-flow__node:visible").count();
    await page.getByRole("button", { name: /^Legend/ }).click(); // folded on the big views
    await page.getByRole("button", { name: "Laws & orders" }).click();
    await expect(page.getByRole("button", { name: "Laws & orders" })).toHaveAttribute("aria-pressed", "false");
    expect(await page.locator(".react-flow__node:visible").count()).toBeLessThan(before);
  });
});
