// App state in one small store. Layers: api/ (network) → this store (state) → components (view).
// Session id lives in memory only (D-87): a reload starts a new conversation. The raw question is never stored.
import { create } from "zustand";
import { ask, AskHttpError } from "@/api/ask";
import { api } from "@/api/client";
import type { Card, Graph } from "@/api/types";
import { askReducer, initialAsk, isBusy, type AskAction, type AskState } from "./askMachine";

export type Tab = "analyze" | "graph";
export type GraphView = "answer" | "session" | "overview";

export interface Answer {
  key: string; // local id: trace id or a counter
  card: Card;
}

export interface Selection {
  id: string;
  /** what the panel can show before /graph/node returns */
  title?: string;
}

interface AppState {
  ask: AskState;
  answers: Answer[]; // oldest first
  sessionGraph: Graph | null;
  graphUnseen: boolean;
  tab: Tab;
  historyOpen: boolean;
  sourceSel: Selection | null; // Analyze tab side panel
  graphView: GraphView;
  graphSel: Selection | null; // Knowledge Graph tab node panel
  questionFilter: number | null; // Conversation view: null = all
  answerFocus: string | null; // which answer "This answer" shows (key); null = latest
  home: boolean; // the hero is shown although a conversation exists (logo click)
  pendingText: string | null; // the typed question, shown only while it is being answered (owner's choice)
  draft: string | null; // a question handed back to the ask box after Stop or a failure
  started: boolean; // a question was asked in this conversation: stay in the chat view
  takeDraft: () => string | null;

  dispatch: (a: AskAction) => void;
  submit: (question: string) => Promise<void>;
  goHome: () => void;
  leaveHome: () => void;
  stop: () => void;
  newConversation: () => Promise<void>;
  setTab: (t: Tab) => void;
  setHistoryOpen: (v: boolean) => void;
  selectSource: (s: Selection | null) => void;
  setGraphView: (v: GraphView) => void;
  selectGraphNode: (s: Selection | null) => void;
  setQuestionFilter: (n: number | null) => void;
  showAnswerInGraph: (key: string) => void;
  refreshSessionGraph: () => Promise<void>;
}

let controller: AbortController | null = null;

function readHash(): Tab {
  return typeof location !== "undefined" && location.hash.startsWith("#/graph") ? "graph" : "analyze";
}

export const useApp = create<AppState>((set, get) => ({
  ask: initialAsk,
  answers: [],
  sessionGraph: null,
  graphUnseen: false,
  tab: readHash(),
  historyOpen: false,
  sourceSel: null,
  graphView: "overview",
  graphSel: null,
  questionFilter: null,
  answerFocus: null,
  home: false,
  pendingText: null,
  draft: null,
  started: false,
  takeDraft: () => {
    const d = get().draft;
    if (d !== null) set({ draft: null });
    return d;
  },

  dispatch: (a) => set((s) => ({ ask: askReducer(s.ask, a) })),

  submit: async (question) => {
    const q = question.trim();
    if (!q || isBusy(get().ask.phase) || get().ask.phase === "rate_limited") return;
    controller?.abort();
    const ctrl = new AbortController();
    controller = ctrl;
    const { dispatch } = get();
    dispatch({ type: "send", now: Date.now() });
    set({ sourceSel: null, home: false, pendingText: q, draft: null, started: true });
    let answered = false;
    try {
      await ask(
        { question: q, session_id: get().ask.sessionId },
        (event) => {
          if (ctrl.signal.aborted) return;
          dispatch({ type: "event", event, now: Date.now() });
          if (event.type === "session" && event.new && get().answers.length && get().ask.sessionRestarted) {
            set({ answers: [], sessionGraph: null, questionFilter: null, answerFocus: null });
          }
          if (event.type === "card") {
            answered = true;
            const card = event.card;
            const key = card.trace_id || `a${Date.now()}`;
            const hasGraph = card.status === "answered" && card.graph?.nodes?.length > 0;
            set((s) => ({
              pendingText: null,
              answers: [...s.answers, { key, card }],
              graphUnseen: hasGraph && s.tab !== "graph" ? true : s.graphUnseen,
              answerFocus: null,
              graphView: hasGraph ? "answer" : s.graphView,
              graphSel: null,
              questionFilter: null,
            }));
            void get().refreshSessionGraph();
          }
        },
        ctrl.signal,
        () => dispatch({ type: "activity", now: Date.now() }),
      );
      if (!ctrl.signal.aborted) dispatch({ type: "ended_without_card", now: Date.now() });
    } catch (e) {
      if (ctrl.signal.aborted || (e as Error).name === "AbortError") return;
      if (e instanceof AskHttpError)
        dispatch({ type: "http_error", status: e.status, detail: e.detail, retryAfter: e.retryAfter, now: Date.now() });
      else dispatch({ type: "network_error", now: Date.now() });
    } finally {
      if (controller === ctrl) {
        controller = null;
        // a failed question goes back to the box; an answered one never does (privacy)
        set({ pendingText: null, draft: answered ? null : q });
      }
    }
  },

  goHome: () => {
    set({ home: true, historyOpen: false });
    get().setTab("analyze");
    if (typeof window !== "undefined") window.scrollTo({ top: 0 });
  },
  leaveHome: () => set({ home: false }),

  stop: () => {
    const back = get().pendingText;
    controller?.abort();
    controller = null;
    set({ pendingText: null, draft: back });
    get().dispatch({ type: "stopped" });
  },

  newConversation: async () => {
    get().stop();
    const old = get().ask.sessionId;
    let sid: string | null = null;
    try {
      sid = (await api.newSession()).session_id;
      if (old) void api.deleteSession(old);
    } catch {
      sid = null; // the next question opens a session anyway
    }
    get().dispatch({ type: "new_session", sessionId: sid });
    set({ answers: [], sessionGraph: null, graphUnseen: false, sourceSel: null, graphSel: null, questionFilter: null, answerFocus: null, graphView: "overview", historyOpen: false, home: false, pendingText: null, started: false });
  },

  setTab: (t) => {
    if (typeof location !== "undefined") {
      const h = t === "graph" ? "#/graph" : "#/analyze";
      if (location.hash !== h) history.replaceState(null, "", h);
    }
    set((s) => ({ tab: t, graphUnseen: t === "graph" ? false : s.graphUnseen }));
  },
  setHistoryOpen: (v) => set({ historyOpen: v }),
  selectSource: (sel) => set({ sourceSel: sel }),
  setGraphView: (v) => set({ graphView: v, graphSel: null }),
  selectGraphNode: (sel) => set({ graphSel: sel }),
  setQuestionFilter: (n) => set({ questionFilter: n }),
  showAnswerInGraph: (key) => {
    set({ answerFocus: key, graphView: "answer", graphSel: null });
    get().setTab("graph");
  },
  refreshSessionGraph: async () => {
    const sid = get().ask.sessionId;
    if (!sid) return;
    try {
      const info = await api.session(sid);
      set({ sessionGraph: info.graph });
    } catch {
      /* the answer graph still works without it */
    }
  },
}));

if (typeof window !== "undefined") {
  window.addEventListener("hashchange", () => {
    const t = readHash();
    if (useApp.getState().tab !== t) useApp.getState().setTab(t);
  });
}

/** The answer the graph tab and source panel should follow. */
export function focusedAnswer(s: Pick<AppState, "answers" | "answerFocus">): Answer | null {
  if (!s.answers.length) return null;
  return s.answers.find((a) => a.key === s.answerFocus) ?? s.answers[s.answers.length - 1];
}
