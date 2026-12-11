// The verdict card (D-16): the one loud element on the page. Same frame for every outcome; non-answers are
// content, not errors (neutral tag + a way forward).
import { useState } from "react";
import { ArrowRight, Ban, ChevronRight, CircleCheck, CircleHelp, Network } from "lucide-react";
import type { Card, GraphNode, SourceRef } from "@/api/types";
import { FAM } from "@/graph/familyStyle";
import { isNumberFromId } from "@/graph/model";
import { familyOfId, useKnownFamilies, useOverview } from "@/graph/useOverview";
import { cn } from "@/lib/cn";
import { followUps } from "@/lib/followups";
import { useApp } from "@/state/store";
import { sourceLine, UnconfirmedBadge } from "./RecordDetails";
import { Examples } from "./Examples";

const STATUS = {
  answered: { label: "Answered from the records", icon: CircleCheck },
  refused: { label: "Outside what FRIDAY covers", icon: Ban },
  couldnt_confirm: { label: "Couldn't confirm", icon: CircleHelp },
} as const;

export function StatusTag({ status }: { status: Card["status"] }) {
  const s = STATUS[status];
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-brand-100 px-2 py-px text-label font-medium text-brand">
      <s.icon aria-hidden className="size-3.5" strokeWidth={1.75} />
      {s.label}
    </span>
  );
}

interface SourceRow {
  id: string;
  title: string;
  source: SourceRef | null;
  flagged: boolean;
}

/** why_sure, plus any record a claim cites that why_sure leaves out (measured gap: docs/09 §1). */
export function sourceRows(card: Card): SourceRow[] {
  const byId = new Map<string, GraphNode>(card.graph.nodes.map((n) => [n.id, n]));
  const rows: SourceRow[] = card.why_sure.map((w) => ({ id: w.id, title: w.title, source: w.source, flagged: byId.get(w.id)?.flagged ?? false }));
  const have = new Set(rows.map((r) => r.id));
  for (const c of card.claims)
    for (const id of c.node_ids) {
      if (have.has(id)) continue;
      const n = byId.get(id);
      if (!n) continue;
      have.add(id);
      rows.push({ id, title: n.title, source: n.source, flagged: n.flagged });
    }
  return rows;
}

export function VerdictCard({ card, entryKey, latest }: { card: Card; entryKey: string; latest: boolean }) {
  const selectSource = useApp((s) => s.selectSource);
  const sourceSel = useApp((s) => s.sourceSel);
  const showInGraph = useApp((s) => s.showAnswerInGraph);
  const submit = useApp((s) => s.submit);
  const busy = useApp((s) => s.ask.phase === "sending" || s.ask.phase === "queued" || s.ask.phase === "streaming");
  const known = useKnownFamilies();
  const ov = useOverview();
  const [stepsOpen, setStepsOpen] = useState(false);
  const answered = card.status === "answered";
  const rows = answered ? sourceRows(card) : [];
  const fups = latest ? followUps(card, ov.data) : [];
  const hasGraph = answered && card.graph.nodes.length > 0;

  return (
    <article
      aria-labelledby={`verdict-${entryKey}`}
      className="animate-fade-in rounded-[12px] border border-rule bg-surface"
      data-testid="verdict-card"
      data-status={card.status}
    >
      <header className="flex items-center justify-between gap-3 rounded-t-[12px] border-b border-rule bg-brand-100/50 px-6 py-2.5">
        <div className="kicker flex min-w-0 items-center gap-2">
          <span>Answer{card.question_n ? ` · Q${card.question_n}` : ""}</span>
          <span className="truncate !normal-case !tracking-normal text-muted" title={card.question}>
            {card.question}
          </span>
        </div>
        <StatusTag status={card.status} />
      </header>

      <div className="px-6 pt-5 pb-6">
        <h2 id={`verdict-${entryKey}`} className="max-w-[68ch] font-serif text-verdict font-semibold text-ink">
          {answered ? card.verdict : card.message}
        </h2>

        {answered && card.explanation.length > 0 && (
          <section className="mt-5 max-w-[68ch]" aria-label="Why">
            <h3 className="kicker mb-1.5">Why</h3>
            <div className="space-y-2 text-prose text-ink">
              {card.explanation.map((s, i) => (
                <p key={i}>{s}</p>
              ))}
            </div>
          </section>
        )}

        {answered && card.what_to_do.length > 0 && (
          <section className="mt-5 max-w-[68ch]" aria-label="What to do">
            <h3 className="kicker mb-1.5">What to do</h3>
            <ol className="space-y-1.5 text-prose text-ink">
              {card.what_to_do.map((s, i) => (
                <li key={i} className="flex gap-3">
                  <span className="ident mt-px w-4 shrink-0 text-right text-muted">{i + 1}</span>
                  <span>{s}</span>
                </li>
              ))}
            </ol>
          </section>
        )}

        {answered && (card.removed_claims > 0 || card.not_in_data.length > 0) && (
          <div className="mt-5 max-w-[68ch] space-y-1 border-l-2 border-rule-strong pl-3 text-meta text-muted" data-testid="trust-note">
            {card.removed_claims > 0 && (
              <p>
                FRIDAY removed {card.removed_claims} {card.removed_claims === 1 ? "statement" : "statements"} it couldn't confirm against the records.
              </p>
            )}
            {card.not_in_data.length > 0 && (
              <p>
                Not in FRIDAY's data, so not answered here:{" "}
                {card.not_in_data.map((x, i) => (
                  <span key={x}>
                    <span className="text-ink">{x}</span>
                    {i < card.not_in_data.length - 1 ? ", " : ""}
                  </span>
                ))}
                .
              </p>
            )}
          </div>
        )}

        {!answered && (
          <div className="mt-5">
            <p className="text-ui text-muted">
              {card.status === "refused"
                ? "FRIDAY can help with questions like these:"
                : "FRIDAY only answers when every fact matches its records. Try asking about one product or grade at a time, for example:"}
            </p>
            <Examples compact />
          </div>
        )}
      </div>

      {answered && rows.length > 0 && (
        <section aria-labelledby={`sources-${entryKey}`} className="border-t border-rule bg-paper px-6 py-4">
          <h3 id={`sources-${entryKey}`} className="kicker mb-2">
            Why we're sure · {rows.length} {rows.length === 1 ? "record" : "records"}
          </h3>
          <ul className="divide-y divide-rule overflow-hidden rounded-[10px] border border-rule bg-surface">
            {rows.map((r) => {
              const s = sourceLine(r.source);
              const fam = familyOfId(r.id, known);
              const on = sourceSel?.id === r.id;
              const isNo = isNumberFromId(r.id);
              return (
                <li key={r.id}>
                  <button
                    type="button"
                    onClick={() => selectSource(on ? null : { id: r.id, title: r.title })}
                    aria-pressed={on}
                    className={cn(
                      "grid w-full grid-cols-[10px_1fr_auto] items-baseline gap-x-3 px-3 py-2 text-left hover:bg-sunk",
                      on && "bg-brand-100 shadow-[inset_3px_0_0_var(--color-brand-700)]",
                    )}
                  >
                    <span aria-hidden className={cn("size-2 translate-y-[-1px] rounded-[1px]", FAM[fam].solidBg)} />
                    <span className="min-w-0">
                      <span className="block truncate text-ui text-ink">{r.title}</span>
                      <span className="mt-0.5 flex flex-wrap items-center gap-x-3 text-meta text-muted">
                        {s && <span className="ident text-ink/80">{isNo && r.id.startsWith("std:") ? isNo : s.doc}</span>}
                        {s?.page && <span>page <span className="ident">{s.page}</span></span>}
                        {s?.clause && <span>clause <span className="ident">{s.clause}</span></span>}
                        {s?.table && <span className="ident">{s.table}</span>}
                        {r.flagged && <UnconfirmedBadge />}
                      </span>
                    </span>
                    <ChevronRight aria-hidden className={cn("size-4 text-muted", on && "text-brand-700")} />
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {(answered || card.steps.length > 0) && (
        <footer className="border-t border-rule px-6 py-3">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            {hasGraph && (
              <button type="button" onClick={() => showInGraph(entryKey)} className="link flex items-center gap-1.5 text-ui font-medium text-brand-700">
                <Network aria-hidden className="size-4" strokeWidth={1.75} />
                See this in the graph
              </button>
            )}
            {card.steps.length > 0 && (
              <button
                type="button"
                aria-expanded={stepsOpen}
                aria-controls={`steps-${entryKey}`}
                onClick={() => setStepsOpen((v) => !v)}
                className="flex items-center gap-1 text-ui text-muted hover:text-ink"
              >
                <ChevronRight aria-hidden className={cn("size-4 transition-transform", stepsOpen && "rotate-90")} />
                How we checked ({card.steps.length} steps)
              </button>
            )}
          </div>
          {stepsOpen && (
            <ol id={`steps-${entryKey}`} className="mt-3 space-y-1 border-l border-rule pl-4 text-meta text-ink">
              {card.steps.map((s, i) => (
                <li key={i} className="flex gap-2">
                  <span className="ident w-4 shrink-0 text-right text-muted">{i + 1}</span>
                  <span>{s}</span>
                </li>
              ))}
            </ol>
          )}
          {fups.length > 0 && (
            <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-rule pt-3" data-testid="follow-ups">
              <span className="kicker mr-1">Ask next</span>
              {fups.map((q) => (
                <button
                  key={q}
                  type="button"
                  disabled={busy}
                  onClick={() => void submit(q)}
                  className="flex items-center gap-1 rounded-full border border-brand-300 bg-brand-100 px-3 py-1 text-meta text-brand hover:border-brand-700 disabled:opacity-50"
                >
                  {q}
                  <ArrowRight aria-hidden className="size-3.5" />
                </button>
              ))}
            </div>
          )}
        </footer>
      )}
    </article>
  );
}
