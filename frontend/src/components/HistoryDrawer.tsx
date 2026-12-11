// This conversation's questions (redacted versions only, D-87), newest first.
import { cn } from "@/lib/cn";
import { useExit } from "@/lib/useExit";
import { scrollBehavior } from "@/lib/motion";
import { useEffect, useRef } from "react";
import { Network, X } from "lucide-react";
import { useApp } from "@/state/store";
import { StatusTag } from "./VerdictCard";

export function HistoryDrawer() {
  const open = useApp((s) => s.historyOpen);
  const setOpen = useApp((s) => s.setHistoryOpen);
  const answers = useApp((s) => s.answers);
  const setTab = useApp((s) => s.setTab);
  const showInGraph = useApp((s) => s.showAnswerInGraph);
  const newConversation = useApp((s) => s.newConversation);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, setOpen]);

  const { render, leaving } = useExit(open);
  if (!render) return null;
  const goTo = (key: string) => {
    setOpen(false);
    setTab("analyze");
    requestAnimationFrame(() => {
      const el = document.getElementById(`answer-${key}`);
      el?.scrollIntoView({ behavior: scrollBehavior(), block: "start" });
      (el?.querySelector("button, [tabindex]") as HTMLElement | null)?.focus({ preventScroll: true });
    });
  };

  return (
    <div className="fixed inset-0 z-40" role="presentation">
      <div className={cn("absolute inset-0 bg-ink/20", leaving ? "animate-fade-out" : "animate-fade-in")} onClick={() => setOpen(false)} aria-hidden />
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="history-title"
        className={cn("absolute top-0 right-0 bottom-0 flex w-[420px] flex-col border-l border-rule bg-surface shadow-float", leaving ? "animate-slide-out-right" : "animate-slide-in-right")}
      >
        <div className="flex h-12 shrink-0 items-center justify-between border-b border-rule px-5">
          <h2 id="history-title" className="text-ui font-semibold text-ink">
            This conversation
          </h2>
          <button
            ref={closeRef}
            type="button"
            onClick={() => setOpen(false)}
            className="grid size-8 place-items-center rounded-[4px] text-muted hover:bg-sunk hover:text-ink"
            aria-label="Close history"
          >
            <X className="size-4" />
          </button>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto p-5">
          {answers.length === 0 ? (
            <p className="text-ui text-muted">No questions yet. Your questions appear here with personal details such as phone numbers removed.</p>
          ) : (
            <ol className="space-y-2">
              {[...answers].reverse().map((a) => (
                <li key={a.key} className="rounded-[12px] border border-rule">
                  <button type="button" onClick={() => goTo(a.key)} className="block w-full px-4 pt-3 pb-2 text-left hover:bg-sunk">
                    <div className="flex items-center justify-between gap-2">
                      <span className="ident text-meta text-muted">Q{a.card.question_n ?? "?"}</span>
                      <StatusTag status={a.card.status} />
                    </div>
                    <p className="mt-1 text-ui text-ink">{a.card.question}</p>
                    <p className="mt-0.5 line-clamp-2 text-meta text-muted">{a.card.status === "answered" ? a.card.verdict : a.card.message}</p>
                  </button>
                  {a.card.status === "answered" && a.card.graph.nodes.length > 0 && (
                    <button
                      type="button"
                      onClick={() => {
                        setOpen(false);
                        showInGraph(a.key);
                      }}
                      className="link mx-4 mb-2 flex min-h-7 items-center gap-1.5 py-1 text-meta text-brand-700"
                    >
                      <Network aria-hidden className="size-3.5" strokeWidth={1.75} />
                      Show its records in the graph
                    </button>
                  )}
                </li>
              ))}
            </ol>
          )}
        </div>
        <div className="shrink-0 border-t border-rule p-5">
          <button
            type="button"
            onClick={() => void newConversation()}
            className="h-8 w-full rounded-[4px] border border-control bg-surface text-ui font-medium text-ink hover:bg-sunk"
          >
            Start a new conversation
          </button>
          <p className="mt-2 text-meta text-muted">FRIDAY forgets a conversation after 24 hours without use, or when it restarts.</p>
        </div>
      </aside>
    </div>
  );
}
