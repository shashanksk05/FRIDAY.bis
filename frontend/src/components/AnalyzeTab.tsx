// Analyze tab (D-96, D-101). On open: only the centred teal hero (name, tagline, ask bar with examples inside);
// the details sit below it. Once a question is asked the hero shrinks and the steps, the verdict card, earlier
// answers and the 380 px source panel appear under it, centred.
import { scrollBehavior } from "@/lib/motion";
import { useEffect, useRef, useState } from "react";
import { ArrowDown, ChevronDown, Info, RotateCcw, X } from "lucide-react";
import { cn } from "@/lib/cn";
import { isBusy } from "@/state/askMachine";
import { useApp, type Answer } from "@/state/store";
import { familyOfId, useKnownFamilies, useOverview } from "@/graph/useOverview";
import { FAM } from "@/graph/familyStyle";
import type { Family } from "@/graph/model";
import { AskBox } from "./AskBox";
import { RecordDetails } from "./RecordDetails";
import { StatusTag, VerdictCard } from "./VerdictCard";
import { StepList } from "./StepList";

export function AnalyzeTab() {
  const ask = useApp((s) => s.ask);
  const answers = useApp((s) => s.answers);
  const dispatch = useApp((s) => s.dispatch);
  const busy = isBusy(ask.phase);
  const latest = answers[answers.length - 1];
  const earlier = answers.slice(0, -1).reverse();
  const showLatest = latest && !busy && ask.phase !== "failed" ? latest : null;
  const fresh = !answers.length && ask.phase === "idle";
  const headingRef = useRef<HTMLDivElement>(null);
  const resultsRef = useRef<HTMLDivElement>(null);
  const [announce, setAnnounce] = useState("");

  // when an answer lands: announce it, and move focus to it (WCAG 4.1.3)
  const lastKey = latest?.key;
  useEffect(() => {
    if (!lastKey || !latest) return;
    const c = latest.card;
    setAnnounce(c.status === "answered" ? `Answer ready: ${c.verdict}` : `FRIDAY couldn't answer: ${c.message}`);
    headingRef.current?.focus({ preventScroll: true });
    headingRef.current?.scrollIntoView({ behavior: scrollBehavior(), block: "start" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastKey]);
  // when a question starts, bring the steps into view
  useEffect(() => {
    if (ask.phase === "sending") resultsRef.current?.scrollIntoView({ behavior: scrollBehavior(), block: "start" });
  }, [ask.phase]);

  return (
    <div>
      <div className="sr-only" role="status" aria-live="polite">
        {announce}
      </div>
      <Hero fresh={fresh} />

      {!fresh && (
        <div ref={resultsRef} className="mx-auto grid w-full max-w-[1200px] scroll-mt-16 grid-cols-[minmax(0,1fr)_380px] gap-8 px-8 pt-8 pb-16">
          <div className="min-w-0 space-y-6">
            {ask.sessionRestarted && (
              <Notice onClose={() => dispatch({ type: "dismiss_notice" })}>
                Your earlier conversation had expired, so FRIDAY started a new one. Follow-up questions will not see the earlier answers.
              </Notice>
            )}

            {(ask.phase === "failed" || ask.phase === "not_ready") && ask.error && (
              <div role="alert" className="flex items-start gap-3 rounded-[10px] border border-amber bg-amber-100 px-4 py-3" data-testid="ask-error">
                <Info aria-hidden className="mt-0.5 size-4 shrink-0 text-amber-text" strokeWidth={2} />
                <div className="flex-1 text-ui text-ink">
                  <p>{ask.error}</p>
                  <p className="mt-1 text-meta text-muted">Your question is back in the box above. Press send to try again.</p>
                </div>
              </div>
            )}

            {ask.phase === "rate_limited" && ask.retryAt && <RateLimit retryAt={ask.retryAt} message={ask.error} />}

            {busy && <StepList ask={ask} />}

            {showLatest && (
              <div ref={headingRef} tabIndex={-1} id={`answer-${showLatest.key}`} className="scroll-mt-16 outline-none">
                <VerdictCard card={showLatest.card} entryKey={showLatest.key} latest />
              </div>
            )}

            {(earlier.length > 0 || (latest && !showLatest)) && (
              <section aria-labelledby="earlier-title" className="pt-2">
                <h2 id="earlier-title" className="kicker mb-2">
                  Earlier in this conversation
                </h2>
                <ul className="space-y-2">
                  {(showLatest ? earlier : [...answers].reverse()).map((a) => (
                    <EarlierAnswer key={a.key} answer={a} />
                  ))}
                </ul>
              </section>
            )}
          </div>
          <SourcePanel />
        </div>
      )}

      <Details />
    </div>
  );
}

function Hero({ fresh }: { fresh: boolean }) {
  return (
    <section
      aria-labelledby="hero-title"
      className={cn("hero-bg on-dark relative flex flex-col items-center px-8 text-center", fresh ? "min-h-[calc(100vh-48px)] justify-center py-16" : "py-10")}
    >
      <div className="w-full max-w-[820px]">
        {fresh ? (
          <>
            <h1 id="hero-title" className="text-[88px] leading-none font-semibold tracking-[0.14em] text-white">
              <span className="bg-[linear-gradient(transparent_58%,rgb(224_165_38/0.9)_58%,rgb(224_165_38/0.9)_86%,transparent_86%)] px-3 [box-decoration-break:clone]">
                FRIDAY
              </span>
            </h1>
            <p className="mt-6 font-serif text-[34px] leading-tight font-semibold text-white">Unravelling BIS</p>
            <p className="mt-3 text-[18px] leading-7 text-white/75">Ask what you want to understand about BIS.</p>
            <p className="mx-auto mt-2 max-w-[60ch] text-ui text-white/55">
              Cement, TMT bars and structural steel, gold hallmarking: answered from the Indian Standards and orders, every number checked
              against the records.
            </p>
          </>
        ) : (
          <h1 id="hero-title" className="mb-4 flex items-baseline justify-center gap-3 text-white">
            <span className="text-[26px] font-semibold tracking-[0.14em]">FRIDAY</span>
            <span className="font-serif text-[20px] text-white/80">Unravelling BIS</span>
          </h1>
        )}
        <div className={fresh ? "mt-10" : ""}>
          <AskBox compact={!fresh} />
        </div>
      </div>
      {fresh && (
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
      )}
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

function EarlierAnswer({ answer }: { answer: Answer }) {
  const [open, setOpen] = useState(false);
  const c = answer.card;
  return (
    <li id={`answer-${answer.key}`} className="scroll-mt-20">
      {open ? (
        <div className="space-y-1">
          <button type="button" onClick={() => setOpen(false)} className="flex items-center gap-1 text-meta text-muted hover:text-ink">
            <ChevronDown aria-hidden className="size-4 rotate-180" /> Collapse Q{c.question_n}
          </button>
          <VerdictCard card={c} entryKey={answer.key} latest={false} />
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-expanded={false}
          className="grid w-full grid-cols-[auto_1fr_auto] items-baseline gap-x-3 rounded-[12px] border border-rule bg-surface px-4 py-3 text-left hover:border-control"
        >
          <span className="ident text-meta text-muted">Q{c.question_n ?? "?"}</span>
          <span className="min-w-0">
            <span className="block truncate text-ui text-ink">{c.question}</span>
            <span className="mt-0.5 block truncate text-meta text-muted">{c.status === "answered" ? c.verdict : c.message}</span>
          </span>
          <StatusTag status={c.status} />
        </button>
      )}
    </li>
  );
}

function SourcePanel() {
  const sel = useApp((s) => s.sourceSel);
  const select = useApp((s) => s.selectSource);
  const answers = useApp((s) => s.answers);
  const known = useKnownFamilies();
  const viewNode = sel ? answers.flatMap((a) => a.card.graph.nodes).find((n) => n.id === sel.id) : undefined;
  return (
    <aside aria-label="Source details" className="sticky top-[80px] max-h-[calc(100vh-112px)] self-start overflow-y-auto rounded-[12px] border border-rule bg-surface">
      {sel ? (
        <div className="relative p-5">
          <button
            type="button"
            onClick={() => select(null)}
            className="absolute top-3 right-3 grid size-8 place-items-center rounded-[4px] text-muted hover:bg-sunk hover:text-ink"
            aria-label="Close source details"
          >
            <X className="size-4" />
          </button>
          <RecordDetails key={sel.id} id={sel.id} family={familyOfId(sel.id, known)} viewNode={viewNode} fallbackTitle={sel.title} />
        </div>
      ) : (
        <div className="p-5">
          <div className="kicker mb-2">Source details</div>
          <p className="text-ui text-ink">Click a record under “Why we're sure” to see where the answer comes from.</p>
          <dl className="mt-4 space-y-3 text-meta">
            <div>
              <dt className="font-medium text-ink">Document, page and clause</dt>
              <dd className="text-muted">The official standard, amendment or order the value was taken from.</dd>
            </div>
            <div>
              <dt className="font-medium text-ink">Stored values</dt>
              <dd className="text-muted">The exact limits FRIDAY checked the answer against.</dd>
            </div>
            <div>
              <dt className="font-medium text-ink">Why it's in this answer</dt>
              <dd className="text-muted">Whether you named it, the answer used it, or it links the two.</dd>
            </div>
          </dl>
          <p className="mt-4 border-t border-rule pt-3 text-meta text-muted">
            FRIDAY is a local demo built from public BIS documents. It is not an official BIS service and can't verify a licence or HUID
            number.
          </p>
        </div>
      )}
    </aside>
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
