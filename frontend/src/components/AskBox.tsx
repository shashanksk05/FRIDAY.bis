// The ask bar (D-101): a rounded, glass-tinted panel on the teal hero, a round send button, and example
// questions inside it. The text area grows with the question instead of scrolling.
// Privacy: the typed text is cleared on send and held only until the request ends; if the request fails
// (not refused: failed) it is put back so the user can ask again. After an answer only the server's redacted
// card.question is shown anywhere.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowUp, Square } from "lucide-react";
import { cn } from "@/lib/cn";
import { isBusy } from "@/state/askMachine";
import { useApp } from "@/state/store";
import { EXAMPLES } from "./Examples";
import { FAM } from "@/graph/familyStyle";

const SOFT_LIMIT = 1000; // the server refuses longer questions with a friendly card
const HARD_LIMIT = 2000;

export function AskBox({ docked }: { docked?: boolean }) {
  const phase = useApp((s) => s.ask.phase);
  const submit = useApp((s) => s.submit);
  const stop = useApp((s) => s.stop);
  const [text, setText] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);
  const busy = isBusy(phase);
  const limited = phase === "rate_limited";

  // a stopped or failed question comes back into the box (kept in the store: the box may have been replaced)
  const draft = useApp((s) => s.draft);
  const takeDraft = useApp((s) => s.takeDraft);
  useEffect(() => {
    if (draft === null || busy) return;
    const back = takeDraft();
    if (back) setText((t) => t || back);
  }, [draft, busy, takeDraft]);

  // grow with the text; never a scrollbar
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [text]);

  const send = (q0?: string) => {
    const q = (q0 ?? text).trim();
    if (!q || busy || limited || q.length > HARD_LIMIT) return;
    setText("");
    void submit(q);
  };

  const examples = EXAMPLES.flatMap((g) => g.questions.slice(0, 2).map((q) => ({ q, family: g.family })));

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        send();
      }}
      className={cn("on-dark w-full rounded-[22px] p-2", docked ? "bg-brand shadow-float" : "glass")}
    >
      <label htmlFor="question" className="sr-only">
        Your question
      </label>
      <div className="flex items-end gap-2 rounded-[16px] bg-white p-1.5 pl-5 shadow-[0_1px_2px_rgb(4_20_19/0.2)]">
        <textarea
          id="question"
          ref={ref}
          rows={1}
          value={text}
          autoFocus
          maxLength={HARD_LIMIT}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              send();
            }
          }}
          placeholder="Ask about cement, TMT bars, structural steel or gold hallmarking…"
          className="min-h-11 flex-1 resize-none overflow-hidden bg-transparent py-2.5 text-[17px] leading-6 text-ink outline-none placeholder:text-muted"
          aria-describedby="ask-hint"
        />
        {busy ? (
          <button
            type="button"
            onClick={stop}
            aria-label="Stop answering"
            title="Stop"
            className="grid size-11 shrink-0 place-items-center rounded-full bg-brand text-white hover:bg-brand-hover"
          >
            <Square className="size-3.5 fill-current" aria-hidden />
          </button>
        ) : (
          <button
            type="submit"
            disabled={!text.trim() || limited}
            aria-label="Send question"
            title="Send (Enter)"
            className="grid size-11 shrink-0 place-items-center rounded-full bg-amber text-ink shadow-[0_2px_8px_rgb(224_165_38/0.45)] transition-colors hover:bg-amber-hover disabled:bg-sunk disabled:text-control disabled:shadow-none"
          >
            <ArrowUp className="size-5" strokeWidth={2.25} aria-hidden />
          </button>
        )}
      </div>

      <div className={cn("px-3", docked ? "pt-1.5 pb-0.5" : "pt-3 pb-1.5")}>
        {!docked && (
        <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Example questions">
          <span className="mr-1 text-label font-medium tracking-[0.04em] text-white/70 uppercase">Try</span>
          {examples.map(({ q, family }) => (
            <button
              key={q}
              type="button"
              disabled={busy || limited}
              onClick={() => send(q)}
              className="flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-meta text-white hover:border-white/40 hover:bg-white/20 disabled:opacity-50"
            >
              <span aria-hidden className={cn("size-1.5 rounded-full", FAM[family].solidBg)} style={{ filter: "brightness(1.6)" }} />
              {q}
            </button>
          ))}
        </div>
        )}
        <div id="ask-hint" className={cn("flex items-start justify-between gap-4 text-meta text-white/65", docked ? "mt-0 text-[12px]" : "mt-2.5")}>
          <span>Answers come only from the BIS standards, laws and orders loaded into FRIDAY, with the document, page and clause.</span>
          {text.length > SOFT_LIMIT * 0.8 && (
            <span className={cn("ident shrink-0", text.length > SOFT_LIMIT ? "text-amber" : "")} aria-live="polite">
              {text.length.toLocaleString("en-IN")} / {SOFT_LIMIT.toLocaleString("en-IN")}
            </span>
          )}
        </div>
      </div>
    </form>
  );
}
