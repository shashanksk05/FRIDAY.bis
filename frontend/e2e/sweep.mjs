// Screenshot sweep: every UI state at 1440×900 and 1280×800, captured in parallel (one browser, many
// contexts, capped concurrency). Output: e2e/shots/*.png and e2e/shots/report.json (console errors per shot).
//   BASE=http://127.0.0.1:5173 node e2e/sweep.mjs [filter]
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";
import { cards, mockAskControllable, mockAskRecorded, mockAskStatus, mockReadEndpoints, recordedEvents } from "./mocks.mjs";

const BASE = process.env.BASE ?? "http://127.0.0.1:5173";
const CONCURRENCY = Number(process.env.CONCURRENCY ?? 3); // 8 GB Mac with Docker running
const OUT = join(dirname(fileURLToPath(import.meta.url)), "shots");
mkdirSync(OUT, { recursive: true });
const filter = process.argv[2];

const ask = async (page, q) => {
  await page.getByLabel("Your question").fill(q);
  await page.getByRole("button", { name: "Send question" }).click();
};
const waitCard = (page) => page.getByTestId("verdict-card").first().waitFor();
const toGraph = async (page) => {
  await page.getByRole("tab", { name: /Knowledge Graph/ }).click();
  await page.locator(".react-flow__node").first().waitFor();
  await page.waitForTimeout(400);
};

const SCENES = {
  "design": { url: "/#/design", full: true, run: async (p) => { await p.getByTestId("verdict-card").first().waitFor(); await p.locator(".react-flow__node").first().waitFor(); await p.waitForTimeout(500); } },
  "starting": { mocks: (p) => mockReadEndpoints(p, { healthy: false }), run: (p) => p.getByTestId("starting").waitFor() },
  "analyze-empty": { mocks: (p) => mockReadEndpoints(p), run: async (p) => { await p.getByText("Unravelling BIS").waitFor(); await p.waitForTimeout(300); } },
  "analyze-empty-details": { full: true, mocks: (p) => mockReadEndpoints(p), run: async (p) => { await p.getByText("How FRIDAY answers", { exact: true }).first().waitFor(); await p.getByText("The knowledge graph holds").waitFor(); } },
  "analyze-queued": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskControllable(p); },
    run: async (p) => { await ask(p, "Is Fe 500D better than Fe 500?"); await p.waitForFunction(() => window.__sse); await p.evaluate(() => { window.__sse.push("session", { session_id: "a".repeat(32), new: true }); window.__sse.push("queued", {}); }); await p.getByText("Yours is next").waitFor(); },
  },
  "analyze-answering": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskControllable(p); },
    run: async (p) => { await ask(p, "Is Fe 500D better than Fe 500?"); await p.waitForFunction(() => window.__sse); await p.evaluate(() => window.__sse.push("session", { session_id: "a".repeat(32), new: true })); await p.getByTestId("answering").waitFor(); },
  },
  "analyze-thread-pending": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g", "steel-compare"]); },
    run: async (p) => { await ask(p, "a"); await waitCard(p); await p.waitForTimeout(300); await ask(p, "b"); await p.getByTestId("verdict-card").nth(1).waitFor(); await p.waitForTimeout(400); },
  },
  "analyze-pending-words": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskControllable(p); },
    run: async (p) => { await ask(p, "Is Fe 500D better than Fe 500 for a two-storey house?"); await p.waitForFunction(() => window.__sse); await p.evaluate(() => window.__sse.push("session", { session_id: "a".repeat(32), new: true })); await p.getByTestId("answering").waitFor(); await p.waitForTimeout(300); },
  },
  "analyze-stopped": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskControllable(p); },
    run: async (p) => { await ask(p, "Is Fe 500D better than Fe 500 for a two-storey house?"); await p.getByTestId("answering").waitFor(); await p.getByTestId("answering").getByRole("button", { name: "Stop" }).click(); await p.getByTestId("stopped").waitFor(); const v = await p.getByLabel("Your question").inputValue(); if (!v.includes("two-storey")) throw new Error("question not restored after Stop: " + JSON.stringify(v)); await p.waitForTimeout(300); },
  },
  "home-with-conversation": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g", "steel-compare"]); },
    run: async (p) => { await ask(p, "a"); await waitCard(p); await ask(p, "b"); await p.getByTestId("verdict-card").nth(1).waitFor(); await p.getByRole("button", { name: "FRIDAY home" }).click(); await p.getByText(/Back to your conversation/).waitFor(); await p.waitForTimeout(400); },
  },
  "analyze-answered": { full: true, mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g"]); }, run: async (p) => { await ask(p, "x"); await waitCard(p); } },
  "analyze-what-to-do": { full: true, mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["cement-buy"]); }, run: async (p) => { await ask(p, "x"); await waitCard(p); } },
  "analyze-trust-note": { full: true, mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["steel-compare"]); }, run: async (p) => { await ask(p, "x"); await waitCard(p); } },
  "analyze-refused": { full: true, mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["offtopic"]); }, run: async (p) => { await ask(p, "x"); await waitCard(p); } },
  "analyze-couldnt-confirm": {
    full: true,
    mocks: async (p) => {
      await mockReadEndpoints(p);
      const c = { ...cards()["offtopic"], status: "couldnt_confirm", question_n: 1, question: "What is the chloride limit for every cement?", message: "FRIDAY couldn't confirm an answer to this against its records, so it isn't showing one." };
      await mockAskRecorded(p, [[["session", { session_id: "a".repeat(32), new: true }], ["card", { card: c }]]]);
    },
    run: async (p) => { await ask(p, "x"); await waitCard(p); },
  },
  "analyze-conversation": {
    full: true,
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g", "gold-followup", "steel-compare"]); },
    run: async (p) => {
      for (const q of ["a", "b", "c"]) { await ask(p, q); await p.getByText(/Q\d/).first().waitFor(); await p.waitForTimeout(150); }
      await p.getByTestId("verdict-card").nth(2).waitFor(); await p.waitForTimeout(400);
    },
  },
  "analyze-error": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, [[["session", { session_id: "a".repeat(32), new: true }], ["error", { message: "Something went wrong while answering. Please ask again.", detail: "x" }]]]); },
    run: async (p) => { await ask(p, "Is OPC 43 allowed for roofs?"); await p.getByTestId("ask-error").waitFor(); },
  },
  "analyze-rate-limit": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskStatus(p, 429, { retryAfter: 23, json: { detail: "Too many questions: 4 per minute." } }); },
    run: async (p) => { await ask(p, "Is OPC 43 allowed for roofs?"); await p.getByTestId("rate-limit").waitFor(); },
  },
  "history-drawer": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g", "gold-followup", "offtopic"]); },
    run: async (p) => { for (const q of ["a", "b", "c"]) { await ask(p, q); await p.waitForTimeout(300); } await p.getByRole("button", { name: /History/ }).click(); await p.getByRole("dialog").waitFor(); },
  },
  "graph-overview": { url: "/#/graph", mocks: (p) => mockReadEndpoints(p), run: async (p) => { await p.locator(".react-flow__node").first().waitFor(); await p.waitForTimeout(600); } },
  "graph-overview-node": {
    url: "/#/graph",
    mocks: (p) => mockReadEndpoints(p),
    run: async (p) => { await p.locator(".react-flow__node").first().waitFor(); await p.getByLabel("Find a record in this graph").fill("IS 1786"); await p.getByRole("option").first().click(); await p.getByText("Source document").waitFor(); await p.waitForTimeout(400); },
  },
  "graph-standard-open": {
    url: "/#/graph",
    mocks: (p) => mockReadEndpoints(p),
    run: async (p) => {
      await p.locator(".react-flow__node").first().waitFor();
      await p.getByLabel("Find a record in this graph").fill("IS 1786");
      await p.getByRole("option").first().click();
      await p.getByRole("button", { name: /Open its \d+ requirement lines/ }).click();
      await p.getByRole("button", { name: "Open grade Fe 500D" }).waitFor();
      await p.waitForTimeout(600);
    },
  },
  "graph-answer": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["steel-compare"]); },
    run: async (p) => { await ask(p, "x"); await waitCard(p); await toGraph(p); },
  },
  "graph-answer-node": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["steel-compare"]); },
    run: async (p) => { await ask(p, "x"); await waitCard(p); await toGraph(p); await p.locator(".react-flow__node", { hasText: "Fe 500D" }).first().click(); await p.getByRole("complementary", { name: "Record details" }).getByText("Why it's in this answer").waitFor(); await p.waitForTimeout(300); },
  },
  "graph-conversation": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g", "gold-followup", "cement-buy"]); },
    run: async (p) => {
      for (const q of ["a", "b", "c"]) { await ask(p, q); await p.waitForTimeout(300); }
      await toGraph(p);
      await p.getByRole("radio", { name: "Conversation" }).click();
      await p.getByRole("button", { name: "Q2" }).click();
      await p.waitForTimeout(500);
    },
  },
  "graph-tab-marker": {
    mocks: async (p) => { await mockReadEndpoints(p); await mockAskRecorded(p, ["gold-1g"]); },
    run: async (p) => { await ask(p, "x"); await waitCard(p); await p.getByRole("tab", { name: /New answer graph ready/ }).waitFor(); },
  },
};

const VIEWPORTS = [
  { name: "1440", width: 1440, height: 900 },
  { name: "1280", width: 1280, height: 800 },
];

const jobs = [];
for (const [name, s] of Object.entries(SCENES)) {
  if (filter && !name.includes(filter)) continue;
  for (const vp of VIEWPORTS) jobs.push({ name, s, vp });
}

const browser = await chromium.launch();
const report = [];
let next = 0;
async function worker() {
  while (next < jobs.length) {
    const { name, s, vp } = jobs[next++];
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: 1, reducedMotion: "reduce" });
    const page = await ctx.newPage();
    const errors = [];
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    page.on("pageerror", (e) => errors.push(String(e)));
    const t0 = Date.now();
    let ok = true;
    try {
      if (s.mocks) await s.mocks(page);
      await page.goto(BASE + (s.url ?? "/#/analyze"));
      await s.run(page);
      if (s.full) await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(150);
      await page.screenshot({ path: join(OUT, `${name}-${vp.name}.png`), fullPage: !!s.full, animations: "disabled" });
    } catch (e) {
      ok = false;
      errors.push(`FAILED: ${String(e).split("\n")[0]}`);
      await page.screenshot({ path: join(OUT, `${name}-${vp.name}-FAILED.png`) }).catch(() => {});
    }
    report.push({ shot: `${name}-${vp.name}`, ok, ms: Date.now() - t0, errors });
    console.log(`${ok ? "ok  " : "FAIL"} ${name}-${vp.name} ${Date.now() - t0}ms${errors.length ? `  (${errors.length} errors)` : ""}`);
    await ctx.close();
  }
}
const t = Date.now();
await Promise.all(Array.from({ length: CONCURRENCY }, worker));
await browser.close();
writeFileSync(join(OUT, "report.json"), JSON.stringify(report, null, 1));
console.log(`${report.filter((r) => r.ok).length}/${report.length} shots in ${((Date.now() - t) / 1000).toFixed(1)} s`);
