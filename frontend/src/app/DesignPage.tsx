// #/design: the living style guide. Every token, the type scale, controls, every card state and every node
// style, rendered with real recorded data (e2e/fixtures). Not linked from the app.
import { useEffect, useState } from "react";
import { ReactFlowProvider } from "@xyflow/react";
import type { Card } from "@/api/types";
import { StepList } from "@/components/StepList";
import { UnconfirmedBadge, TypeTag } from "@/components/RecordDetails";
import { StatusTag, VerdictCard } from "@/components/VerdictCard";
import { Segmented } from "@/components/ui/Segmented";
import { buildAnswer, type Built } from "@/graph/build";
import { GraphCanvas } from "@/graph/GraphCanvas";
import { FAMILY_NAME, type Family } from "@/graph/model";
import { useKnownFamilies } from "@/graph/useOverview";
import { initialAsk, type AskState } from "@/state/askMachine";
import type { GraphNode, NodeLabel } from "@/api/types";

function hexToRgb(h: string) {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function lum(h: string) {
  const [r, g, b] = hexToRgb(h).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
const contrast = (a: string, b: string) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return ((x + 0.05) / (y + 0.05)).toFixed(1);
};

const NEUTRALS: [string, string, string][] = [
  ["paper", "#FBFAF8", "Page background"],
  ["surface", "#FFFFFF", "Cards and panels"],
  ["sunk", "#F4F2EE", "Inset areas, hover"],
  ["rule", "#E4E0D9", "Hairlines (decorative)"],
  ["control", "#8A8178", "Input and button borders"],
  ["muted", "#5F5A53", "Secondary text"],
  ["ink", "#1C1A17", "Text, primary action, focus"],
];
const FAMS: Record<Exclude<Family, "other">, [string, string, string, string]> = {
  cement: ["#F1EEE9", "#8A8178", "#78716A", "#4E4842"],
  steel: ["#E7EEF5", "#5A7FA6", "#3C6590", "#264B70"],
  gold: ["#FAF0D7", "#B07D12", "#9A6B00", "#704C00"],
  law: ["#F7E7E8", "#A4434F", "#8E2A37", "#7A1F2C"],
};

const TYPE: [string, string, string, string][] = [
  ["Verdict", "font-serif text-verdict font-semibold", "Source Serif 4 · 24/32 · 600", "The minimum yield strength of Fe 500D is 500 MPa."],
  ["Display", "text-display font-semibold", "Plex Sans · 32/40 · 600", "Check a building or jewellery rule"],
  ["Title", "text-title font-semibold", "Plex Sans · 20/28 · 600", "Hallmarking exemptions"],
  ["Prose", "text-prose", "Plex Sans · 16/24", "Gold jewellery must normally carry a hallmark when sold in notified districts."],
  ["UI", "text-ui", "Plex Sans · 14/20", "Searching the standards"],
  ["Meta", "text-meta text-muted", "Plex Sans · 13/18", "Matched IS 1786 · page 6 · clause 5.7"],
  ["Label", "kicker", "Plex Sans · 12/16 · caps +4%", "Why we're sure"],
  ["Identifier", "ident text-meta", "Plex Mono · 13/18 · 500", "IS 1786:2008 · cl 8.1 · Fe 500D · 500 MPa"],
];

const fakeAsk = (steps: number, extra?: Partial<AskState>): AskState => {
  const t0 = 0;
  const nodes = ["guards", "intent", "resolve", "search", "templates", "assemble", "answer", "factcheck", "card"];
  const lines: Record<string, string | null> = {
    guards: "Checked the question: safe and on topic",
    intent: "Understood: a limit question about steel (Fe 500D, TMT bars)",
    resolve: "Matched IS 1786",
    search: "Searched the standards: 1 best matches",
    templates: null,
    assemble: "Gathered the complete records: IS 1786:2008",
    answer: null,
    factcheck: "Checked: every fact matches its source ✓",
    card: null,
  };
  const labels: Record<string, string> = {
    guards: "Checking your question", intent: "Understanding what you're asking", resolve: "Matching names to the standards",
    search: "Searching the standards", templates: "Looking up exact values", assemble: "Gathering the complete records",
    answer: "Writing the answer", factcheck: "Checking every fact against the data", card: "Preparing your answer",
  };
  return {
    ...initialAsk,
    phase: "streaming",
    startedAt: Date.now() - 4200 - steps * 1500,
    lastActivity: Date.now(),
    steps: nodes.slice(0, steps).map((n, i) => ({ node: n, label: labels[n], line: lines[n], at: t0 + 1200 + i * 1500, attempt: 1 })),
    ...extra,
  };
};

const ALL_TYPES: [NodeLabel, string, string][] = [
  ["Regulation", "reg:SO-205E-2020", "S.O. 205(E)"],
  ["Provision", "prov:SO-205E-2020:x", "Hallmarking exemptions"],
  ["RegulationItem", "item:SO-3716E-2024:1", "Hot rolled steel strips"],
  ["Amendment", "amd:IS-1786-2008:A3", "IS 1786 Amendment 3"],
  ["Standard", "std:IS-1786-2008", "TMT bars / reinforcement steel (sariya)"],
  ["Grade", "grade:IS-1786-2008:Fe500D", "Fe 500D (IS 1786)"],
  ["Requirement", "req:IS-1786-2008:Fe500D:yield", "Yield strength (0.2% proof stress): at least 500 MPa"],
  ["TestMethod", "tm:IS-1608-1:tensile", "Tensile test of metals (IS 1608)"],
];

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} className="border-t border-rule py-10">
      <h2 className="kicker mb-5">{title}</h2>
      {children}
    </section>
  );
}

export function DesignPage() {
  const [cards, setCards] = useState<Record<string, Card> | null>(null);
  const [seg, setSeg] = useState<"a" | "b" | "c">("a");
  const known = useKnownFamilies();
  const [graphs, setGraphs] = useState<{ answer?: Built; types?: Built; roles?: Built }>({});

  useEffect(() => {
    void import("../../e2e/fixtures/cards.json").then((m) => setCards(m.default as unknown as Record<string, Card>));
  }, []);
  useEffect(() => {
    if (!cards) return;
    const mk = (label: NodeLabel, id: string, title: string, role: GraphNode["role"], flagged = false): GraphNode => ({
      id, label, title, why: [], data: label === "Standard" ? { category: "steel" } : {}, source: null, highlight: role === "cited", role, flagged,
    });
    const types = { nodes: ALL_TYPES.map(([l, id, t]) => mk(l, id, t, "link")), edges: [] };
    const roles = {
      nodes: [
        mk("Grade", "grade:IS-1417-2016:22K", "22 K (IS 1417)", "named"),
        mk("Grade", "grade:IS-1417-2016:18K", "18 K (IS 1417)", "cited"),
        mk("Grade", "grade:IS-1417-2016:14K", "14 K (IS 1417)", "link"),
        mk("Grade", "grade:IS-1417-2016:20K", "20 K (IS 1417)", "context"),
        mk("Grade", "grade:IS-1417-2016:24K", "24 KF (IS 1417)", "link", true),
      ],
      edges: [],
    };
    void Promise.all([buildAnswer(cards["steel-compare"].graph, known), buildAnswer(types, known), buildAnswer(roles, known)]).then(([answer, t, r]) =>
      setGraphs({ answer, types: t, roles: r }),
    );
  }, [cards, known]);

  const couldnt: Card | null = cards
    ? {
        ...cards["offtopic"],
        status: "couldnt_confirm",
        question: "What is the exact chloride limit for every cement type?",
        message: "FRIDAY couldn't confirm an answer to this against its records, so it isn't showing one.",
        question_n: 7,
        steps: cards["gold-1g"].steps,
      }
    : null;

  return (
    <div className="min-h-screen bg-paper">
      <header className="sticky top-0 z-30 flex h-12 items-center gap-6 border-b border-rule bg-surface px-8">
        <span className="text-[17px] font-semibold tracking-[0.08em]">FRIDAY</span>
        <span className="text-meta text-muted">Design reference · Standard Sheet (D-91)</span>
        <nav className="ml-auto flex gap-4 text-ui">
          {["colour", "type", "controls", "cards", "steps", "graph"].map((s) => (
            <a key={s} href={`#/design/${s}`} onClick={(e) => { e.preventDefault(); document.getElementById(s)?.scrollIntoView(); }} className="link capitalize">
              {s}
            </a>
          ))}
        </nav>
      </header>
      <main className="mx-auto max-w-[1200px] px-8 pb-24">
        <div className="py-10">
          <h1 className="text-display font-semibold">Design reference</h1>
          <p className="mt-2 max-w-[68ch] text-prose text-muted">
            A light, paper-and-ink style taken from the documents FRIDAY reads: hairline rules instead of shadows, one accent (ink),
            colour kept for the four families of records. Values are computed live from the tokens in <span className="ident">src/styles/index.css</span>.
          </p>
        </div>

        <Section id="colour" title="1 · Colour">
          <div className="grid grid-cols-7 gap-3">
            {NEUTRALS.map(([name, hex, use]) => (
              <div key={name} className="overflow-hidden rounded-[4px] border border-rule bg-surface">
                <div className="h-16 border-b border-rule" style={{ background: hex }} />
                <div className="p-2 text-meta">
                  <div className="font-medium">{name}</div>
                  <div className="ident text-muted">{hex}</div>
                  <div className="text-muted">{use}</div>
                  <div className="ident mt-1 text-[11px] text-muted">{contrast(hex, "#FBFAF8")}:1 on paper</div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-6 grid grid-cols-4 gap-3">
            {(Object.keys(FAMS) as (keyof typeof FAMS)[]).map((f) => {
              const [fill, border, solid, text] = FAMS[f];
              return (
                <div key={f} className="overflow-hidden rounded-[4px] border border-rule bg-surface">
                  <div className="flex h-16 items-center gap-2 px-3" style={{ background: fill, borderBottom: `1px solid ${border}` }}>
                    <span className="size-4 rounded-[2px]" style={{ background: solid }} />
                    <span className="text-ui font-semibold" style={{ color: text }}>{FAMILY_NAME[f]}</span>
                  </div>
                  <dl className="grid grid-cols-[56px_1fr_auto] gap-x-2 gap-y-0.5 p-2 text-meta">
                    {[["fill", fill, "—"], ["border", border, `${contrast(border, "#FBFAF8")}:1`], ["solid", solid, `${contrast(solid, "#FFFFFF")}:1`], ["text", text, `${contrast(text, fill)}:1 on fill`]].map(([k, v, c]) => (
                      <div key={k} className="contents">
                        <dt className="text-muted">{k}</dt>
                        <dd className="ident">{v}</dd>
                        <dd className="ident text-[11px] text-muted">{c}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
              );
            })}
          </div>
          <p className="mt-4 max-w-[68ch] text-meta text-muted">
            Rule: family colours appear only on graph nodes, family dots and type tags. Buttons, links and focus are ink. Statuses
            are neutral tags with an icon and a word, never red or green.
          </p>
        </Section>

        <Section id="type" title="2 · Type">
          <table className="w-full border-collapse">
            <tbody>
              {TYPE.map(([name, cls, spec, sample]) => (
                <tr key={name} className="border-b border-rule align-baseline">
                  <td className="w-28 py-3 text-meta text-muted">{name}</td>
                  <td className="ident w-64 py-3 text-[12px] text-muted">{spec}</td>
                  <td className={`py-3 ${cls}`}>{sample}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-4 text-meta text-muted">
            Numbers use tabular lining figures. Hindi text falls back to IBM Plex Sans Devanagari: <span className="text-ui text-ink">हॉलमार्क अनिवार्य है</span>.
          </p>
        </Section>

        <Section id="controls" title="3 · Controls, tags and spacing">
          <div className="flex flex-wrap items-center gap-3">
            <button className="h-8 rounded-[4px] bg-brand px-3 text-ui font-medium text-paper">Ask</button>
            <button className="h-8 rounded-[4px] border border-control bg-surface px-3 text-ui text-ink">New conversation</button>
            <button className="h-8 rounded-[4px] border border-ink bg-surface px-3 text-ui font-medium text-ink">Stop</button>
            <button disabled className="h-8 rounded-[4px] bg-rule-strong px-3 text-ui font-medium text-surface">Ask (disabled)</button>
            <a className="link text-ui" href="#/design">A text link</a>
            <Segmented label="Demo" value={seg} onChange={setSeg} options={[{ value: "a", label: "This answer" }, { value: "b", label: "Conversation" }, { value: "c", label: "All standards" }]} />
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <StatusTag status="answered" />
            <StatusTag status="refused" />
            <StatusTag status="couldnt_confirm" />
            <UnconfirmedBadge />
            {(["cement", "steel", "gold", "law"] as Family[]).map((f) => (
              <TypeTag key={f} label={f === "law" ? "Regulation" : "Standard"} family={f} />
            ))}
          </div>
          <div className="mt-6 flex items-end gap-3">
            {[4, 8, 12, 16, 24, 32, 48].map((s) => (
              <div key={s} className="text-center">
                <div className="bg-ink" style={{ width: s, height: s }} />
                <div className="ident mt-1 text-[11px] text-muted">{s}</div>
              </div>
            ))}
            <span className="ml-4 text-meta text-muted">Spacing scale (px). Radius: tags 2 · controls 4 · cards 6.</span>
          </div>
        </Section>

        <Section id="cards" title="4 · Verdict card, every outcome (recorded answers)">
          {!cards ? (
            <p className="text-muted">Loading recorded answers…</p>
          ) : (
            <div className="grid grid-cols-2 gap-6">
              <div className="space-y-6">
                <VerdictCard card={cards["gold-1g"]} entryKey="d1" latest />
                <VerdictCard card={cards["cement-buy"]} entryKey="d2" latest={false} />
              </div>
              <div className="space-y-6">
                <VerdictCard card={cards["steel-compare"]} entryKey="d3" latest />
                <VerdictCard card={cards["offtopic"]} entryKey="d4" latest={false} />
                {couldnt && <VerdictCard card={couldnt} entryKey="d5" latest={false} />}
              </div>
            </div>
          )}
        </Section>

        <Section id="steps" title="5 · While FRIDAY works">
          <div className="grid grid-cols-3 gap-6">
            <StepList ask={{ ...fakeAsk(0), phase: "queued" }} />
            <StepList ask={fakeAsk(4)} />
            <StepList ask={fakeAsk(8, { steps: [...fakeAsk(8).steps, { node: "answer", label: "Writing the answer", line: null, at: 14000, attempt: 2 }] })} />
          </div>
        </Section>

        <Section id="graph" title="6 · Graph nodes">
          <div className="grid grid-cols-2 gap-6">
            <Frame title="Every type, left to right in its column">{graphs.types && <Canvas b={graphs.types} />}</Frame>
            <Frame title="Roles: named · cited · link · context · unconfirmed">{graphs.roles && <Canvas b={graphs.roles} />}</Frame>
            <div className="col-span-2">
              <Frame title="A real answer graph: “Is Fe 500D better than Fe 550D for a house?”" tall>
                {graphs.answer && <Canvas b={graphs.answer} />}
              </Frame>
            </div>
          </div>
        </Section>
      </main>
    </div>
  );
}

function Frame({ title, children, tall }: { title: string; children: React.ReactNode; tall?: boolean }) {
  return (
    <div className="overflow-hidden rounded-[6px] border border-rule bg-surface">
      <div className="border-b border-rule px-4 py-2 text-meta text-muted">{title}</div>
      <div className={tall ? "h-[420px]" : "h-[300px]"}>{children}</div>
    </div>
  );
}

function Canvas({ b }: { b: Built }) {
  return (
    <ReactFlowProvider>
      <GraphCanvas nodes={b.nodes} edges={b.edges} onSelect={() => {}} ariaLabel="Example graph" />
    </ReactFlowProvider>
  );
}
