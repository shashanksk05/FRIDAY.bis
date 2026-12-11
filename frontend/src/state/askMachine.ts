// The life of one question, as a pure reducer (unit-tested in askMachine.test.ts).
// idle → sending → (queued) → streaming → done | failed | rate_limited | not_ready
// The raw question is never kept here (privacy): only the server's redacted card.question is shown later.
import type { AskEvent } from "@/api/ask";
import type { Card } from "@/api/types";

export interface StepState {
  node: string;
  label: string;
  line: string | null;
  at: number; // ms since the question was sent
  attempt: number; // 1, or 2+ when answer/factcheck repeat on a retry
}

export type AskPhase = "idle" | "sending" | "queued" | "streaming" | "done" | "failed" | "rate_limited" | "not_ready";

export interface AskState {
  phase: AskPhase;
  startedAt: number | null;
  lastActivity: number | null;
  steps: StepState[];
  card: Card | null;
  error: string | null;
  retryAt: number | null; // epoch ms when a 429 lifts
  sessionId: string | null;
  sessionRestarted: boolean; // server said new:true although we had sent a session id
  stopped: boolean; // the user pressed Stop on the last question
}

export const initialAsk: AskState = {
  phase: "idle",
  startedAt: null,
  lastActivity: null,
  steps: [],
  card: null,
  error: null,
  retryAt: null,
  sessionId: null,
  sessionRestarted: false,
  stopped: false,
};

export type AskAction =
  | { type: "send"; now: number }
  | { type: "event"; event: AskEvent; now: number }
  | { type: "activity"; now: number }
  | { type: "http_error"; status: number; detail: string; retryAfter?: number; now: number }
  | { type: "network_error"; now: number }
  | { type: "ended_without_card"; now: number }
  | { type: "stopped" }
  | { type: "rate_limit_over" }
  | { type: "new_session"; sessionId: string | null }
  | { type: "dismiss_notice" };

export const MESSAGES = {
  network: "The connection to FRIDAY was lost before the answer arrived. Your question may still finish on the server; ask again to see it.",
  ended: "FRIDAY stopped before sending an answer. Please ask again.",
  tooLong: "That question is too long. Please shorten it to under 1,000 characters.",
  invalid: "FRIDAY couldn't read that question. Please rephrase it.",
  notReady: "FRIDAY is still starting up. It will be ready in a moment.",
  rateLimited: "You've asked 4 questions in the last minute.",
} as const;

export function askReducer(s: AskState, a: AskAction): AskState {
  switch (a.type) {
    case "send":
      return {
        ...s,
        phase: "sending",
        startedAt: a.now,
        lastActivity: a.now,
        steps: [],
        card: null,
        error: null,
        retryAt: null,
        sessionRestarted: false,
        stopped: false,
      };
    case "activity":
      return s.phase === "sending" || s.phase === "queued" || s.phase === "streaming" ? { ...s, lastActivity: a.now } : s;
    case "event": {
      const e = a.event;
      const at = s.startedAt ? a.now - s.startedAt : 0;
      const base = { ...s, lastActivity: a.now };
      switch (e.type) {
        case "session":
          return {
            ...base,
            sessionId: e.session_id,
            sessionRestarted: Boolean(e.new && s.sessionId && s.sessionId !== e.session_id),
          };
        case "queued":
          return { ...base, phase: "queued" };
        case "step": {
          const attempt = s.steps.filter((x) => x.node === e.node).length + 1;
          return {
            ...base,
            phase: "streaming",
            steps: [...s.steps, { node: e.node, label: e.label, line: e.line ?? null, at, attempt }],
          };
        }
        case "card":
          return { ...base, phase: "done", card: e.card };
        case "error":
          return { ...base, phase: "failed", error: e.message || MESSAGES.ended };
      }
      return base;
    }
    case "http_error": {
      if (a.status === 429)
        return { ...s, phase: "rate_limited", retryAt: a.now + (a.retryAfter ?? 60) * 1000, error: a.detail || MESSAGES.rateLimited };
      if (a.status === 503) return { ...s, phase: "not_ready", error: MESSAGES.notReady };
      if (a.status === 413) return { ...s, phase: "failed", error: MESSAGES.tooLong };
      if (a.status === 422) return { ...s, phase: "failed", error: /1000|1,000|2000|2,000|at most|too long|max/i.test(a.detail) ? MESSAGES.tooLong : MESSAGES.invalid };
      return { ...s, phase: "failed", error: a.detail || MESSAGES.ended };
    }
    case "network_error":
      return s.phase === "done" ? s : { ...s, phase: "failed", error: MESSAGES.network };
    case "ended_without_card":
      return s.phase === "done" || s.phase === "failed" ? s : { ...s, phase: "failed", error: MESSAGES.ended };
    case "stopped":
      return { ...s, phase: "idle", steps: [], error: null, stopped: true };
    case "rate_limit_over":
      return s.phase === "rate_limited" ? { ...s, phase: "idle", retryAt: null, error: null } : s;
    case "new_session":
      return { ...initialAsk, sessionId: a.sessionId };
    case "dismiss_notice":
      return { ...s, sessionRestarted: false };
  }
}

/** True while a question is in flight. */
export const isBusy = (p: AskPhase) => p === "sending" || p === "queued" || p === "streaming";
