// Live progress while FRIDAY answers (D-17, D-84). All nine steps are drawn at once (queued), then each turns
// running → done with its reasoning line. Progress never goes backwards; a retry reads "checking again".
import { useEffect, useState } from "react";
import { Check, Clock } from "lucide-react";
import { PIPELINE_STEPS } from "@/api/types";
import { cn } from "@/lib/cn";
import type { AskState } from "@/state/askMachine";

function useNow(active: boolean) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!active) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [active]);
  return now;
}

const secs = (ms: number) => `${(ms / 1000).toFixed(ms < 10000 ? 1 : 0)} s`;

export function StepList({ ask }: { ask: AskState }) {
  const running = ask.phase === "sending" || ask.phase === "queued" || ask.phase === "streaming";
  const now = useNow(running);
  const elapsed = ask.startedAt ? Math.max(0, now - ask.startedAt) : 0;
  const doneNodes = new Map<string, (typeof ask.steps)[number]>();
  for (const s of ask.steps) doneNodes.set(s.node, s); // latest attempt wins
  const lastIdx = Math.max(-1, ...ask.steps.map((s) => PIPELINE_STEPS.findIndex((p) => p.node === s.node)));
  const currentIdx = ask.phase === "queued" ? -1 : Math.min(lastIdx + 1, PIPELINE_STEPS.length - 1);
  const current = PIPELINE_STEPS[currentIdx];
  const retrying = ask.steps.some((s) => s.attempt > 1);
  const stalled = running && ask.lastActivity !== null && now - ask.lastActivity > 30000;

  const headline =
    ask.phase === "queued"
      ? "Another question is being answered. Yours is next."
      : ask.phase === "sending"
        ? "Sending your question…"
        : `Step ${currentIdx + 1} of ${PIPELINE_STEPS.length} · ${current?.label ?? ""}`;

  return (
    <section aria-labelledby="working-title" className="rounded-[12px] border border-rule bg-surface">
      <div className="flex items-center justify-between gap-4 border-b border-rule px-5 py-3">
        <div className="min-w-0">
          <div className="kicker">Working on your answer</div>
          <h2 id="working-title" className="mt-0.5 text-ui font-medium text-ink" aria-live="polite" aria-atomic="true">
            {headline}
          </h2>
        </div>
        <div className="shrink-0 text-right text-meta text-muted" data-dynamic>
          {elapsed >= 10000 ? (
            <span className="flex items-center gap-1.5">
              <Clock className="size-3.5" aria-hidden strokeWidth={1.75} />
              <span className="ident" data-testid="elapsed">{Math.round(elapsed / 1000)} s</span>
              <span>· usually 10–30 s</span>
            </span>
          ) : (
            <span>Usually 10–30 seconds</span>
          )}
        </div>
      </div>
      <div className="h-[3px] bg-sunk" aria-hidden>
        <div
          className="h-full bg-brand-700 transition-[width] duration-500"
          style={{ width: `${Math.max(3, ((lastIdx + 1) / PIPELINE_STEPS.length) * 100)}%` }}
        />
      </div>
      <ol className="px-5 py-3">
        {PIPELINE_STEPS.map((p, i) => {
          const done = doneNodes.get(p.node);
          const isCurrent = running && ask.phase !== "queued" && ask.phase !== "sending" ? i === currentIdx && !done : false;
          const isFirstWhileSending = ask.phase === "sending" && i === 0;
          const state = done ? "done" : isCurrent || isFirstWhileSending ? "running" : "queued";
          return (
            <li key={p.node} className="relative flex gap-3 pb-2.5 last:pb-0">
              {i < PIPELINE_STEPS.length - 1 && (
                <span aria-hidden className={cn("absolute top-5 bottom-0 left-[7px] w-px", done ? "bg-brand-700" : "bg-rule")} />
              )}
              <span
                aria-hidden
                className={cn(
                  "relative z-[1] mt-0.5 grid size-[15px] shrink-0 place-items-center rounded-full border",
                  state === "done" && "border-brand bg-brand text-paper",
                  state === "running" && "border-brand-700 bg-surface",
                  state === "queued" && "border-rule-strong bg-surface",
                )}
              >
                {state === "done" && <Check className="size-2.5" strokeWidth={3} />}
                {state === "running" && <span className="size-[7px] animate-pulse-dot rounded-full bg-brand-700" />}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline justify-between gap-3">
                  <span className={cn("text-ui", state === "queued" ? "text-muted" : "text-ink", state === "running" && "font-medium")}>
                    {done && done.attempt > 1 ? `${p.label} (checking again)` : p.label}
                    <span className="sr-only">{state === "done" ? ", done" : state === "running" ? ", in progress" : ", waiting"}</span>
                  </span>
                  {done && (
                    <span className="ident shrink-0 text-[11.5px] text-muted" data-dynamic>
                      {secs(done.at)}
                    </span>
                  )}
                </div>
                {done?.line && <p className="text-meta text-muted">{done.line}</p>}
              </div>
            </li>
          );
        })}
      </ol>
      {(retrying || stalled) && (
        <p className="border-t border-rule px-5 py-2 text-meta text-muted">
          {stalled
            ? "This is taking longer than usual. FRIDAY is still connected and working."
            : "The first draft didn't pass the fact check, so FRIDAY is writing it again from the records."}
        </p>
      )}
    </section>
  );
}
