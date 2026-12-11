// POST /api/ask and read its server-sent events (D-84).
// Rules: never retry a question automatically (it would be asked twice); keep-alive comments only prove the
// link is alive; the caller cancels with an AbortSignal (Stop button, new question).
import { createParser, type EventSourceMessage } from "eventsource-parser";
import type { Card, StepEvent } from "./types";

export type AskEvent =
  | { type: "session"; session_id: string; new: boolean }
  | { type: "queued" }
  | ({ type: "step" } & StepEvent)
  | { type: "card"; card: Card }
  | { type: "error"; message: string; detail?: string };

export class AskHttpError extends Error {
  constructor(
    public status: number,
    public detail: string,
    public retryAfter?: number,
  ) {
    super(detail);
  }
}

const KINDS = new Set(["session", "queued", "step", "card", "error"]);

/** Turn raw SSE messages into typed events; unknown events are ignored. Exported for unit tests. */
export function toAskEvent(m: Pick<EventSourceMessage, "event" | "data">): AskEvent | null {
  const kind = m.event ?? "message";
  if (!KINDS.has(kind)) return null;
  let data: Record<string, unknown> = {};
  try {
    data = m.data ? JSON.parse(m.data) : {};
  } catch {
    return null;
  }
  return { ...data, type: kind } as AskEvent;
}

function detailOf(body: unknown, fallback: string): string {
  const d = (body as { detail?: unknown } | null)?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d.length) return String((d[0] as { msg?: string }).msg ?? fallback);
  return fallback;
}

export async function ask(
  body: { question: string; session_id?: string | null },
  onEvent: (e: AskEvent) => void,
  signal: AbortSignal,
  onActivity?: () => void,
): Promise<void> {
  const payload: Record<string, string> = { question: body.question };
  if (body.session_id) payload.session_id = body.session_id; // no other field: the server refuses extras (422)
  const res = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!res.ok || !res.body) {
    const parsed = await res.json().catch(() => null);
    const ra = Number(res.headers.get("Retry-After"));
    throw new AskHttpError(res.status, detailOf(parsed, res.statusText), Number.isFinite(ra) && ra > 0 ? ra : undefined);
  }
  const parser = createParser({
    onEvent: (m) => {
      const e = toAskEvent(m);
      if (e) onEvent(e);
    },
    onComment: () => onActivity?.(), // ": keep-alive"
  });
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      onActivity?.();
      parser.feed(value);
    }
    parser.reset({ consume: true });
  } finally {
    reader.releaseLock();
  }
}
