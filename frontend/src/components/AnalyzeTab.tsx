// Analyze tab (D-96, D-101, owner's chat change 2026-12-11). Before the first question: the centred teal hero
// with the ask bar, and the details below. After it: one conversation thread, questions and answers one after
// the other (oldest first), with the ask bar docked at the bottom. The retrieval steps and the side source
// panel are not shown (owner's request).
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowDown, ArrowLeft, Info, RotateCcw, Square, X } from "lucide-react";
import { scrollBehavior } from "@/lib/motion";
import { cn } from "@/lib/cn";
import { isBusy } from "@/state/askMachine";
import { useApp } from "@/state/store";
import { useOverview } from "@/graph/useOverview";
import { FAM } from "@/graph/familyStyle";
import type { Family } from "@/graph/model";
import { AskBox } from "./AskBox";
import { VerdictCard } from "./VerdictCard";

export function AnalyzeTab() {
  const started = useApp((s) => s.started);
  const home = useApp((s) => s.home);
  const fresh = !started;
  const showHero = fresh || home;
  // keyed so switching between home and the thread fades instead of jumping
  return showHero ? (
    <div key="home" className="animate-fade-in">
      <Hero />
      <Details />
    </div>
  ) : (
    <div key="thread" className="animate-fade-in">
      <Thread />
    </div>
  );
}

function Thread() {
  const ask = useApp((s) => s.ask);
  const answers = useApp((s) => s.answers);
  const dispatch = useApp((s) => s.dispatch);
  const busy = isBusy(ask.phase);
  const pendingText = useApp((s) => s.pendingText);
  const stop = useApp((s) => s.stop);
  const [announce, setAnnounce] = useState("");
  const pendingRef = useRef<HTMLLIElement>(null);
  const lastKey = answers[answers.length - 1]?.key;

  // a new question: show its place at the bottom of the thread
  useLayoutEffect(() => {
    if (ask.phase === "sending") pendingRef.current?.scrollIntoView({ behavior: scrollBehavior(), block: "end" });
  }, [ask.phase]);
  // its answer arrived: bring the start of that turn into view and announce it (WCAG 4.1.3)
  useEffect(() => {
    if (!lastKey) return;
    const a = answers[answers.length - 1];
    setAnnounce(a.card.status === "answered" ? `Answer ready: ${a.card.verdict}` : `FRIDAY couldn't answer: ${a.card.message}`);
    const el = document.getElementById(`answer-${lastKey}`);
    el?.scrollIntoView({ behavior: scrollBehavior(), block: "start" });
    el?.focus({ preventScroll: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastKey]);

  return (
    <div className="flex min-h-[calc(100vh-48px)] flex-col">
      <div className="sr-only" role="status" aria-live="polite">
        {announce}
      </div>
      <ol className="mx-auto w-full max-w-[820px] flex-1 space-y-8 px-6 pt-8 pb-10" aria-label="This conversation">
        {answers.map((a, i) => (
          <li key={a.key} id={`answer-${a.key}`} tabIndex={-1} className="scroll-mt-16 space-y-3 outline-none">
            <QuestionBubble n={a.card.question_n} text={a.card.question} />
            <VerdictCard card={a.card} entryKey={a.key} latest={i === answers.length - 1 && !busy} />
          </li>
        ))}
        {busy && (
          <li ref={pendingRef} className="scroll-mt-16 space-y-3">
            <QuestionBubble pending text={pendingText ?? undefined} />
            <Answering queued={ask.phase === "queued"} startedAt={ask.startedAt} onStop={stop} />
          </li>
        )}
        {ask.stopped && ask.phase === "idle" && (
          <li className="animate-fade-in">
            <div role="status" className="flex items-center gap-3 rounded-[12px] border border-rule bg-surface px-4 py-3 text-ui text-ink" data-testid="stopped">
              <Square aria-hidden className="size-3.5 fill-current text-muted" />
              Stopped. Your question is back in the box below, ready to edit or send again.
            </div>
          </li>
        )}
        {ask.sessionRestarted && (
          <li>
            <Notice onClose={() => dispatch({ type: "dismiss_notice" })}>
              Your earlier conversation had expired, so FRIDAY started a new one. Follow-up questions will not see the earlier answers.
            </Notice>
          </li>
        )}
        {(ask.phase === "failed" || ask.phase === "not_ready") && ask.error && (
          <li>
            <div role="alert" className="flex items-start gap-3 rounded-[12px] border border-amber bg-amber-100 px-4 py-3" data-testid="ask-error">
              <Info aria-hidden className="mt-0.5 size-4 shrink-0 text-amber-text" strokeWidth={2} />
              <div className="flex-1 text-ui text-ink">
                <p>{ask.error}</p>
                <p className="mt-1 text-meta text-muted">Your question is back in the box below. Press send to try again.</p>
              </div>
            </div>
          </li>
        )}
        {ask.phase === "rate_limited" && ask.retryAt && (
          <li>
            <RateLimit retryAt={ask.retryAt} message={ask.error} />
          </li>
        )}
      </ol>

      {/* the ask bar, docked at the bottom of the screen */}
      <div className="sticky bottom-0 z-20 bg-gradient-to-t from-paper via-paper/95 to-paper/0 px-6 pt-6 pb-5">
        <div className="mx-auto max-w-[820px]">
          <AskBox docked />
        </div>
      </div>
    </div>
  );
}

/** The user's side of a turn. Only the server's redacted question is ever shown (privacy rule). */
/** The user's side of a turn: the typed words while waiting, then the server's cleaned-up version. */
function QuestionBubble({ n, text, pending }: { n?: number; text?: string; pending?: boolean }) {
  return (
    <div className="flex animate-fade-in justify-end">
      <div className="max-w-[80%] rounded-[18px] rounded-br-[6px] bg-brand px-4 py-2.5 text-white">
        <div className="text-[11px] font-medium tracking-[0.04em] text-white/60 uppercase">{pending ? "You asked" : `Question ${n ?? ""}`}</div>
        <p className="text-prose whitespace-pre-wrap">{text ?? "…"}</p>
      </div>
    </div>
  );
}

/** While FRIDAY works: one calm line, no pipeline steps (owner's request). */
function Answering({ queued, startedAt, onStop }: { queued: boolean; startedAt: number | null; onStop: () => void }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const secs = startedAt ? Math.floor((now - startedAt) / 1000) : 0;
  return (
    <div className="flex animate-fade-in items-center gap-3 rounded-[12px] border border-rule bg-surface px-5 py-3" data-testid="answering">
      <span aria-hidden className="flex gap-1">
        {[0, 1, 2].map((i) => (
          <span key={i} className="size-2 animate-pulse-dot rounded-full bg-brand-700" style={{ animationDelay: `${i * 0.2}s` }} />
        ))}
      </span>
      <p className="text-ui text-ink" role="status">
        {queued ? "Another question is being answered. Yours is next." : "FRIDAY is finding the answer in the standards…"}
      </p>
      <span className="ml-auto flex items-center gap-3">
        {secs >= 10 && (
          <span className="ident text-meta text-muted" data-dynamic>
            {secs} s · usually 10–30 s
          </span>
        )}
        <button
          type="button"
          onClick={onStop}
          className="flex h-8 items-center gap-1.5 rounded-full border border-control px-3 text-ui text-ink transition-colors hover:border-ink hover:bg-sunk"
        >
          <Square aria-hidden className="size-3 fill-current" />
          Stop
        </button>
      </span>
    </div>
  );
}

function Hero() {
  const answers = useApp((s) => s.answers);
  const started = useApp((s) => s.started);
  const leaveHome = useApp((s) => s.leaveHome);
  return (
    <section aria-labelledby="hero-title" className="hero-bg on-dark relative flex min-h-[calc(100vh-48px)] flex-col items-center justify-center px-8 py-16 text-center">
      <div className="w-full max-w-[820px]">
        <h1 id="hero-title" className="text-[88px] leading-none font-semibold tracking-[0.14em] text-white">
          <span className="bg-[linear-gradient(transparent_58%,rgb(224_165_38/0.9)_58%,rgb(224_165_38/0.9)_86%,transparent_86%)] px-3 [box-decoration-break:clone]">
            FRIDAY
          </span>
        </h1>
        <p className="mt-6 font-serif text-[34px] leading-tight font-semibold text-white">Unravelling BIS</p>
        <p className="mt-3 text-[18px] leading-7 text-white/75">Ask what you want to understand about BIS.</p>
        <div className="mt-10">
          <AskBox />
        </div>
        {started && (
          <button
            type="button"
            onClick={leaveHome}
            className="mt-6 inline-flex items-center gap-2 rounded-full border border-white/25 px-4 py-1.5 text-ui text-white transition-colors hover:bg-white/10"
          >
            <ArrowLeft aria-hidden className="size-4" />
            Back to your conversation{answers.length > 0 ? ` · ${answers.length} ${answers.length === 1 ? "question" : "questions"}` : ""}
          </button>
        )}
      </div>
      <a
        href="#details"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("details")?.scrollIntoView({ behavior: scrollBehavior() });
        }}
        className="absolute bottom-6 flex items-center gap-1.5 text-meta text-white/60 hover:text-white"
      >
        How FRIDAY answers
        <ArrowDown aria-hidden className="size-4" />
      </a>
    </section>
  );
}

const HOW = [
  { n: "1", title: "Understands the question", text: "Works out what you're asking about: the product, the grade or karat, and whether it's a rule, a limit or a comparison." },
  { n: "2", title: "Finds the records", text: "Looks it up in a knowledge graph built by hand from the official standards, amendments, laws and orders." },
  { n: "3", title: "Checks every fact", text: "Every number, unit and date in the answer is checked against the records. Anything that doesn't match is removed." },
];
const COVER: { family: Family; title: string; text: string }[] = [
  { family: "cement", title: "Cement", text: "OPC, PPC, slag, white, composite and LC3 cement: strength, setting time, fineness and bag markings." },
  { family: "steel", title: "Steel", text: "TMT bars (sariya, IS 1786) from Fe 415 to Fe 700, and structural steel (IS 2062): strength, stretch, chemistry." },
  { family: "gold", title: "Gold", text: "Hallmarking: karats, fineness, HUID, and which articles must be hallmarked (IS 1417 and the Hallmarking Order)." },
];

function Details() {
  const ov = useOverview();
  const counts = ov.data?.counts;
  const stds = (f: Family) => ov.data?.nodes.filter((n) => n.label === "Standard" && (n.data as { category?: string }).category === f).length ?? 0;
  return (
    <section id="details" aria-labelledby="details-title" className="scroll-mt-12 border-t border-rule bg-surface">
      <div className="mx-auto max-w-[1100px] px-8 py-16">
        <h2 id="details-title" className="text-center text-title font-semibold text-ink">
          How FRIDAY answers
        </h2>
        <ol className="mt-8 grid grid-cols-3 gap-6">
          {HOW.map((h) => (
            <li key={h.n} className="rounded-[14px] border border-rule bg-paper p-6">
              <span className="grid size-9 place-items-center rounded-full bg-brand text-ui font-semibold text-amber">{h.n}</span>
              <h3 className="mt-4 text-prose font-semibold text-ink">{h.title}</h3>
              <p className="mt-1.5 text-ui text-muted">{h.text}</p>
            </li>
          ))}
        </ol>

        <h2 className="mt-16 text-center text-title font-semibold text-ink">What it covers</h2>
        <div className="mt-8 grid grid-cols-3 gap-6">
          {COVER.map((c) => (
            <div key={c.family} className={cn("rounded-[14px] border p-6", FAM[c.family].fill, FAM[c.family].border)}>
              <div className="flex items-baseline justify-between">
                <h3 className={cn("text-prose font-semibold", FAM[c.family].text)}>{c.title}</h3>
                {stds(c.family) > 0 && (
                  <span className={cn("ident text-meta", FAM[c.family].text)}>
                    {stds(c.family)} {stds(c.family) === 1 ? "standard" : "standards"}
                  </span>
                )}
              </div>
              <p className="mt-2 text-ui text-ink">{c.text}</p>
            </div>
          ))}
        </div>
        {counts && (
          <p className="mt-6 text-center text-meta text-muted">
            The knowledge graph holds <span className="ident text-ink">{counts.Standard}</span> standards,{" "}
            <span className="ident text-ink">{counts.Grade}</span> grades, <span className="ident text-ink">{counts.Requirement}</span> requirement
            lines, <span className="ident text-ink">{counts.Regulation}</span> laws and orders and <span className="ident text-ink">{counts.Provision}</span> rules.
          </p>
        )}

        <div className="mx-auto mt-12 max-w-[760px] rounded-[14px] border border-rule bg-paper p-6 text-center">
          <h3 className="text-ui font-semibold text-ink">Not covered well yet</h3>
          <p className="mt-1 text-ui text-muted">
            Questions in Hindi or Hinglish, complaints and penalties, and silver. For those, use the official BIS Care app or the BIS website.
            FRIDAY is a local demo built from public BIS documents. It is not an official BIS service and can't verify a licence or HUID number.
          </p>
        </div>
      </div>
    </section>
  );
}

function Notice({ children, onClose }: { children: React.ReactNode; onClose: () => void }) {
  return (
    <div role="status" className="flex items-start gap-3 rounded-[12px] border border-rule-strong bg-surface px-4 py-3 text-ui text-ink" data-testid="session-notice">
      <RotateCcw aria-hidden className="mt-0.5 size-4 shrink-0" strokeWidth={1.75} />
      <p className="flex-1">{children}</p>
      <button type="button" onClick={onClose} className="grid size-6 place-items-center rounded-[4px] text-muted hover:bg-sunk" aria-label="Dismiss">
        <X className="size-4" />
      </button>
    </div>
  );
}

function RateLimit({ retryAt, message }: { retryAt: number; message: string | null }) {
  const over = useApp((s) => s.dispatch);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(t);
  }, []);
  const left = Math.max(0, Math.ceil((retryAt - now) / 1000));
  useEffect(() => {
    if (left === 0) over({ type: "rate_limit_over" });
  }, [left, over]);
  const mm = Math.floor(left / 60);
  const ss = String(left % 60).padStart(2, "0");
  return (
    <div role="status" className="flex items-center gap-4 rounded-[12px] border border-rule-strong bg-surface px-4 py-3" data-testid="rate-limit">
      <span className={cn("ident text-title text-ink")} data-dynamic>
        {mm}:{ss}
      </span>
      <div className="text-ui text-ink">
        <p>You've asked 4 questions in the last minute. You can ask again when the timer ends.</p>
        {message && !/4 questions/.test(message) && <p className="text-meta text-muted">{message}</p>}
      </div>
    </div>
  );
}
