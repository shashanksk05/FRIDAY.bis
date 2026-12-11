// Network mocks built from responses recorded from the real backend (e2e/fixtures). Used by the Playwright
// tests and by the screenshot sweep, so every UI state can be captured deterministically and in parallel.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const FIX = join(dirname(fileURLToPath(import.meta.url)), "fixtures");
const read = (f) => readFileSync(join(FIX, f), "utf8");
export const fixture = (f) => JSON.parse(read(f));
export const cards = () => fixture("cards.json");

/** An SSE body from a list of [event, data] pairs. */
export const sse = (events) => ": keep-alive\n\n" + events.map(([e, d]) => `event: ${e}\ndata: ${JSON.stringify(d)}\n\n`).join("");

/** Steps + card of a recorded answer, re-numbered as question n of session sid. */
export function recordedEvents(name, { sid = "a".repeat(32), n, isNew = false } = {}) {
  const raw = read(`stream-${name}.txt`);
  const out = [["session", { session_id: sid, new: isNew }]];
  let ev = null;
  for (const line of raw.split("\n")) {
    if (line.startsWith("event:")) ev = line.slice(6).trim();
    else if (line.startsWith("data:") && ev && ev !== "session") {
      const d = JSON.parse(line.slice(5));
      if (ev === "card" && n) d.card.question_n = n;
      out.push([ev, d]);
    }
  }
  return out;
}

/** Health, overview, node, expand and session endpoints from fixtures. */
export async function mockReadEndpoints(page, { healthy = true, sessionGraph } = {}) {
  await page.route("**/api/health", (r) =>
    r.fulfill({ json: healthy ? fixture("health.json") : { ok: false, error: null, neo4j: true, graph: false, busy: false, rate_limit_per_minute: 4 } }),
  );
  await page.route("**/api/graph", (r) => r.fulfill({ body: read("overview.json"), contentType: "application/json" }));
  await page.route("**/api/graph/expand**", (r) => r.fulfill({ body: read("expand-is1786.json"), contentType: "application/json" }));
  await page.route("**/api/graph/node**", (r) => {
    const id = new URL(r.request().url()).searchParams.get("id");
    if (id === "std:IS-1786-2008") return r.fulfill({ body: read("node-is1786.json"), contentType: "application/json" });
    if (id === "grade:IS-1786-2008:Fe500D") return r.fulfill({ body: read("node-fe500d.json"), contentType: "application/json" });
    const ov = fixture("overview.json").nodes.find((n) => n.id === id);
    const all = Object.values(cards()).flatMap((c) => c.graph?.nodes ?? []);
    const found = ov ?? all.find((n) => n.id === id) ?? fixture("expand-is1786.json").nodes.find((n) => n.id === id);
    return found ? r.fulfill({ json: { ...found, neighbours: { Standard: 1 } } }) : r.fulfill({ status: 404, json: { detail: "unknown node" } });
  });
  await page.route("**/api/sessions", (r) => r.fulfill({ json: { session_id: "b".repeat(32) } }));
  await page.route(/\/api\/sessions\/[0-9a-f]{32}$/, (r) =>
    r.request().method() === "DELETE" ? r.fulfill({ status: 204 }) : r.fulfill({ json: sessionGraph ?? fixture("session.json") }),
  );
}

/** /api/ask answers with a recorded stream, all at once (final states). */
export async function mockAskRecorded(page, names) {
  let i = 0;
  await page.route("**/api/ask", (r) => {
    const name = names[Math.min(i, names.length - 1)];
    i += 1;
    const events = typeof name === "string" ? recordedEvents(name, { n: i }) : name;
    return r.fulfill({ status: 200, headers: { "content-type": "text/event-stream" }, body: sse(events) });
  });
}

export async function mockAskStatus(page, status, { retryAfter, json } = {}) {
  await page.route("**/api/ask", (r) =>
    r.fulfill({ status, headers: retryAfter ? { "retry-after": String(retryAfter) } : {}, json: json ?? { detail: "Too many questions" } }),
  );
}

/**
 * A /api/ask the test drives: window.__sse.push(event, data) and window.__sse.close().
 * route.fulfill can't stream, so intermediate states use a fetch stub in the page.
 */
export async function mockAskControllable(page) {
  await page.addInitScript(() => {
    const orig = window.fetch.bind(window);
    window.__sse = null;
    window.fetch = async (input, init) => {
      if (String(typeof input === "string" ? input : input.url).endsWith("/api/ask")) {
        const enc = new TextEncoder();
        const stream = new ReadableStream({
          start(c) {
            window.__sse = {
              push: (e, d) => c.enqueue(enc.encode(`event: ${e}\ndata: ${JSON.stringify(d)}\n\n`)),
              comment: () => c.enqueue(enc.encode(": keep-alive\n\n")),
              close: () => c.close(),
            };
          },
        });
        return new Response(stream, { headers: { "content-type": "text/event-stream" } });
      }
      return orig(input, init);
    };
  });
}
