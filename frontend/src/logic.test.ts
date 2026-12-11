// Unit tests for the page's logic layers (no browser): SSE parsing, the ask state machine, the graph model,
// follow-up questions. Real recorded backend responses from e2e/fixtures are the inputs.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { createParser } from "eventsource-parser";
import { toAskEvent, type AskEvent } from "@/api/ask";
import type { Card, OverviewGraph } from "@/api/types";
import { askReducer, initialAsk, isBusy, MESSAGES } from "@/state/askMachine";
import { familyMap, formatValue, HIDDEN_FIELDS, isNumberFromId, splitRequirement, standardIdOf } from "@/graph/model";
import { followUps } from "@/lib/followups";

const FIX = join(import.meta.dirname, "..", "e2e", "fixtures");
const text = (f: string) => readFileSync(join(FIX, f), "utf8");
const json = <T>(f: string) => JSON.parse(text(f)) as T;

function parseStream(raw: string, chunk: number): { events: AskEvent[]; comments: number } {
  const events: AskEvent[] = [];
  let comments = 0;
  const p = createParser({ onEvent: (m) => { const e = toAskEvent(m); if (e) events.push(e); }, onComment: () => comments++ });
  for (let i = 0; i < raw.length; i += chunk) p.feed(raw.slice(i, i + chunk));
  p.reset({ consume: true });
  return { events, comments };
}

describe("SSE parsing", () => {
  const raw = text("stream-steel-compare.txt");
  it.each([1, 7, 64, 100000])("gives the same events when split into %i-char chunks", (n) => {
    const { events } = parseStream(raw, n);
    expect(events.map((e) => e.type)).toEqual(["session", ...Array(9).fill("step"), "card"]);
    const card = events.at(-1) as Extract<AskEvent, { type: "card" }>;
    expect(card.card.status).toBe("answered");
  });
  it("ignores keep-alive comments and unknown events", () => {
    const { events, comments } = parseStream(": keep-alive\n\nevent: ping\ndata: {}\n\n: keep-alive\n\nevent: queued\ndata: {}\n\n", 5);
    expect(comments).toBe(2);
    expect(events).toEqual([{ type: "queued" }]);
  });
  it("drops an unfinished last event (spec); the page then reports 'ended without an answer'", () => {
    const { events } = parseStream('event: queued\ndata: {}\n\nevent: error\ndata: {"message":"boom"}', 3);
    expect(events).toEqual([{ type: "queued" }]);
  });
});

describe("ask state machine", () => {
  const now = 1_000;
  const send = askReducer(initialAsk, { type: "send", now });
  it("runs sending → queued → streaming → done", () => {
    expect(send.phase).toBe("sending");
    let s = askReducer(send, { type: "event", event: { type: "session", session_id: "a".repeat(32), new: true }, now: now + 10 });
    expect(s.sessionId).toBe("a".repeat(32));
    expect(s.sessionRestarted).toBe(false); // first session is not a restart
    s = askReducer(s, { type: "event", event: { type: "queued" }, now: now + 20 });
    expect(s.phase).toBe("queued");
    s = askReducer(s, { type: "event", event: { type: "step", node: "guards", label: "Checking", line: "ok" }, now: now + 2000 });
    expect(s.phase).toBe("streaming");
    expect(s.steps[0]).toMatchObject({ node: "guards", at: 2000, attempt: 1 });
    s = askReducer(s, { type: "event", event: { type: "step", node: "answer", label: "Writing", line: null }, now: now + 3000 });
    s = askReducer(s, { type: "event", event: { type: "step", node: "answer", label: "Writing", line: null }, now: now + 4000 });
    expect(s.steps.at(-1)!.attempt).toBe(2);
    expect(isBusy(s.phase)).toBe(true);
    s = askReducer(s, { type: "event", event: { type: "card", card: { status: "refused" } as Card }, now: now + 5000 });
    expect(s.phase).toBe("done");
    expect(isBusy(s.phase)).toBe(false);
  });
  it("flags a restarted session only when an earlier one existed", () => {
    const had = { ...send, sessionId: "b".repeat(32) };
    const s = askReducer(had, { type: "event", event: { type: "session", session_id: "c".repeat(32), new: true }, now });
    expect(s.sessionRestarted).toBe(true);
  });
  it("maps HTTP errors to plain states", () => {
    const r429 = askReducer(send, { type: "http_error", status: 429, detail: "Too many", retryAfter: 23, now });
    expect(r429).toMatchObject({ phase: "rate_limited", retryAt: now + 23_000 });
    expect(askReducer(r429, { type: "rate_limit_over" }).phase).toBe("idle");
    expect(askReducer(send, { type: "http_error", status: 503, detail: "", now }).phase).toBe("not_ready");
    expect(askReducer(send, { type: "http_error", status: 413, detail: "", now }).error).toBe(MESSAGES.tooLong);
    expect(askReducer(send, { type: "http_error", status: 422, detail: "String should have at most 2000 characters", now }).error).toBe(MESSAGES.tooLong);
  });
  it("treats a stream that ends without a card as a failure, but not after a card", () => {
    expect(askReducer(send, { type: "ended_without_card", now }).phase).toBe("failed");
    const done = { ...send, phase: "done" as const };
    expect(askReducer(done, { type: "ended_without_card", now }).phase).toBe("done");
    expect(askReducer(done, { type: "network_error", now }).phase).toBe("done");
  });
  it("Stop returns to idle with no steps", () => {
    const s = askReducer({ ...send, phase: "streaming", steps: [{ node: "guards", label: "", line: null, at: 1, attempt: 1 }] }, { type: "stopped" });
    expect(s).toMatchObject({ phase: "idle", steps: [] });
  });
});

describe("graph model", () => {
  it("reads IS numbers from ids", () => {
    expect(isNumberFromId("std:IS-1786-2008")).toBe("IS 1786:2008");
    expect(isNumberFromId("std:IS-1489-1-2015")).toBe("IS 1489 (Part 1):2015");
    expect(isNumberFromId("req:IS-1786-2008:Fe500D:yield_stress_min")).toBe("IS 1786:2008");
    expect(isNumberFromId("tm:IS-1418:fire_assay")).toBe("IS 1418");
    expect(isNumberFromId("reg:SO-205E-2020")).toBeNull();
    expect(standardIdOf("grade:IS-1786-2008:Fe500D")).toBe("std:IS-1786-2008");
  });
  it("splits both requirement title formats", () => {
    expect(splitRequirement("Yield strength (0.2% proof stress): at least 500 MPa")).toEqual({ name: "Yield strength (0.2% proof stress)", limit: "at least 500 MPa" });
    expect(splitRequirement("Fe 550D: Elongation at break at least 14.5 %")).toEqual({ name: "Fe 550D · Elongation at break", limit: "at least 14.5 %" });
    expect(splitRequirement("Marking")).toEqual({ name: "Marking", limit: "" });
  });
  it("gives every overview node a family; laws are their own family", () => {
    const ov = json<OverviewGraph>("overview.json");
    const fam = familyMap(ov);
    const byLabel = (l: string) => ov.nodes.filter((n) => n.label === l).map((n) => fam.get(n.id));
    expect(new Set(byLabel("Regulation"))).toEqual(new Set(["law"]));
    expect(fam.get("std:IS-1786-2008")).toBe("steel");
    expect(fam.get("std:IS-1417-2016")).toBe("gold");
    expect(byLabel("Grade").every((f) => f === "cement" || f === "steel" || f === "gold")).toBe(true);
    expect(byLabel("Amendment").every((f) => f !== "other" && f !== "law")).toBe(true);
  });
  it("derives a requirement's family from its standard even when the standard isn't in the graph", () => {
    const known = familyMap(json<OverviewGraph>("overview.json"));
    const fam = familyMap({ nodes: [{ id: "req:IS-1786-2008:Fe500D:yield_stress_min", label: "Requirement", title: "", why: [], data: {}, source: null, highlight: true, role: "cited", flagged: false }], edges: [] }, known);
    expect(fam.get("req:IS-1786-2008:Fe500D:yield_stress_min")).toBe("steel");
  });
  it("never shows BIS clause text (D-65)", () => {
    expect(HIDDEN_FIELDS.has("original_text")).toBe(true);
  });
  it("formats stored values", () => {
    expect(formatValue("value", "500.0")).toBe("500");
    expect(formatValue("limit_type", "min")).toBe("at least");
    expect(formatValue("value", 14.5)).toBe("14.5");
  });
});

describe("follow-up questions", () => {
  const cards = json<Record<string, Card>>("cards.json");
  const ov = json<OverviewGraph>("overview.json");
  it("suggests a neighbouring grade and a test for a steel comparison", () => {
    const f = followUps(cards["steel-compare"], ov);
    expect(f.length).toBeGreaterThan(0);
    expect(f.length).toBeLessThanOrEqual(3);
    expect(f.some((q) => /tested\?$/.test(q) || /different from/.test(q))).toBe(true);
  });
  it("suggests nothing for a refusal", () => {
    expect(followUps(cards["offtopic"], ov)).toEqual([]);
  });
  it("never suggests something already in the answer", () => {
    const f = followUps(cards["gold-followup"], ov);
    expect(f.every((q) => !q.includes("22 K different from 22 K"))).toBe(true);
  });
});
