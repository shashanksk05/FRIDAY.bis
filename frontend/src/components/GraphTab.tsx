// Knowledge Graph tab (D-77, D-86, D-88, D-97): This answer · Conversation · All standards, a legend that
// filters, search-to-focus, and the read-only node panel.
import { useEffect, useMemo, useRef, useState } from "react";
import { ReactFlowProvider, useReactFlow } from "@xyflow/react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, Search, X } from "lucide-react";
import { api } from "@/api/client";
import type { Graph, GraphNode } from "@/api/types";
import { buildAnswer, buildOverview, buildStandard, type Built, type FNode } from "@/graph/build";
import { FAM } from "@/graph/familyStyle";
import { useFocus } from "@/graph/focus";
import { GraphCanvas } from "@/graph/GraphCanvas";
import { FAMILY_NAME, isNumberOf, type Family } from "@/graph/model";
import { familyOfId, useKnownFamilies, useOverview } from "@/graph/useOverview";
import { cn } from "@/lib/cn";
import { useExit } from "@/lib/useExit";
import { focusedAnswer, useApp, type GraphView } from "@/state/store";
import { RecordDetails } from "./RecordDetails";
import { Segmented } from "./ui/Segmented";

const FAMILIES: Family[] = ["cement", "steel", "gold", "law"];

export function GraphTab() {
  return (
    <ReactFlowProvider>
      <GraphTabInner />
    </ReactFlowProvider>
  );
}

function useBuilt(view: GraphView, answerGraph: Graph | null, sessionGraph: Graph | null, openStd: GraphNode | null) {
  const known = useKnownFamilies();
  const ov = useOverview();
  const expand = useQuery({
    queryKey: ["expand", openStd?.id],
    queryFn: () => api.expand(openStd!.id),
    enabled: view === "overview" && !!openStd,
    staleTime: Infinity,
  });
  const [built, setBuilt] = useState<Built | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    let job: Promise<Built> | null = null;
    if (view === "answer" && answerGraph) job = buildAnswer(answerGraph, known);
    else if (view === "session" && sessionGraph) job = buildAnswer(sessionGraph, known, { showQuestions: true });
    else if (view === "overview" && openStd && expand.data) job = buildStandard(openStd, expand.data, known);
    else if (view === "overview" && !openStd && ov.data) job = buildOverview(ov.data);
    if (!job) {
      setBuilt(null);
      return;
    }
    setBusy(true);
    setError(null);
    job
      .then((b) => live && setBuilt(b))
      .catch(() => live && setError("Couldn't arrange this graph. Try switching views."))
      .finally(() => live && setBusy(false));
    return () => {
      live = false;
    };
  }, [view, answerGraph, sessionGraph, openStd, expand.data, ov.data, known]);

  const loading = busy || (view === "overview" && (openStd ? expand.isLoading : ov.isLoading));
  const loadError = view === "overview" && (openStd ? expand.isError : ov.isError) ? "Couldn't load the knowledge graph from FRIDAY." : null;
  return { built, loading, error: error ?? loadError, known };
}

function GraphTabInner() {
  const view = useApp((s) => s.graphView);
  const setView = useApp((s) => s.setGraphView);
  const answers = useApp((s) => s.answers);
  const answerFocus = useApp((s) => s.answerFocus);
  const sessionGraph = useApp((s) => s.sessionGraph);
  const qFilter = useApp((s) => s.questionFilter);
  const setQFilter = useApp((s) => s.setQuestionFilter);
  const sel = useApp((s) => s.graphSel);
  // keep the last record on screen while its panel slides out
  const lastSel = useRef(sel);
  if (sel) lastSel.current = sel;
  const panel = useExit(!!sel);
  const panelSel = sel ?? lastSel.current;
  const select = useApp((s) => s.selectGraphNode);
  const setTab = useApp((s) => s.setTab);
  const [openStd, setOpenStd] = useState<GraphNode | null>(null);
  const [hiddenFam, setHiddenFam] = useState<Set<Family>>(new Set());
  // the legend covers the left edge: open on small answer graphs, folded on the big views
  const [legendOpen, setLegendOpen] = useState(view === "answer");
  const setBase = useFocus((s) => s.setBase);
  const rf = useReactFlow();

  const answer = focusedAnswer({ answers, answerFocus });
  const answerGraph = answer?.card.status === "answered" && answer.card.graph.nodes.length ? answer.card.graph : null;
  const { built, loading, error, known } = useBuilt(view, answerGraph, sessionGraph, openStd);

  // question filter → fade everything not from that question
  useEffect(() => {
    if (view !== "session" || qFilter === null || !sessionGraph) return setBase(null);
    const ids = new Set<string>();
    for (const n of sessionGraph.nodes) if (n.questions?.includes(qFilter)) ids.add(n.id);
    for (const e of sessionGraph.edges) if (e.questions?.includes(qFilter)) ids.add(`${e.from}|${e.label}|${e.to}`);
    setBase(ids);
  }, [view, qFilter, sessionGraph, setBase]);

  // legend filter → hide families (layout positions stay)
  const shown = useMemo(() => {
    if (!built) return null;
    if (!hiddenFam.size) return built;
    const hide = (n: FNode) => n.type !== "region" && hiddenFam.has((n.data as { family: Family }).family);
    const nodes = built.nodes.map((n) => (hide(n) ? { ...n, hidden: true } : n));
    const gone = new Set(nodes.filter((n) => n.hidden).map((n) => n.id));
    const edges = built.edges.map((e) => (gone.has(e.source) || gone.has(e.target) ? { ...e, hidden: true } : e));
    return { nodes, edges };
  }, [built, hiddenFam]);

  const questionsInSession = useMemo(() => {
    const s = new Set<number>();
    sessionGraph?.nodes.forEach((n) => n.questions?.forEach((q) => s.add(q)));
    return [...s].sort((a, b) => a - b);
  }, [sessionGraph]);

  const selNode = useMemo(() => {
    if (!panelSel || !built) return undefined;
    const n = built.nodes.find((x) => x.id === panelSel.id && x.type === "sheet");
    return n ? (n.data as { node: GraphNode }).node : undefined;
  }, [panelSel, built]);

  const focusIds = useMemo(() => {
    if (view === "answer" && answerGraph) return answerGraph.nodes.filter((n) => n.highlight).map((n) => n.id);
    if (view === "session" && qFilter !== null && sessionGraph) return sessionGraph.nodes.filter((n) => n.questions?.includes(qFilter)).map((n) => n.id);
    return undefined;
  }, [view, answerGraph, qFilter, sessionGraph]);

  const [term, setTerm] = useState("");
  const searchables = useMemo(
    () => (built?.nodes ?? []).filter((n) => n.type === "sheet").map((n) => ({ id: n.id, node: (n.data as { node: GraphNode }).node })),
    [built],
  );
  const matches = useMemo(() => {
    const t = term.trim().toLowerCase();
    if (t.length < 2) return [];
    const rank = { Standard: 0, Regulation: 1, Grade: 2, TestMethod: 3, Provision: 4, RegulationItem: 5, Amendment: 6, Requirement: 7 } as const;
    return searchables
      .map(({ id, node }) => {
        const no = (isNumberOf(node) ?? "").toLowerCase();
        const title = node.title.toLowerCase();
        const hit = no.startsWith(t) ? 0 : title.startsWith(t) ? 1 : title.includes(t) || no.includes(t) ? 2 : -1;
        return { id, node, score: hit < 0 ? -1 : hit * 10 + rank[node.label] };
      })
      .filter((m) => m.score >= 0)
      .sort((a, b) => a.score - b.score)
      .slice(0, 8);
  }, [term, searchables]);
  const goTo = (id: string, title: string) => {
    select({ id, title });
    setTerm("");
    void rf.fitView({ nodes: [{ id }], padding: 0.6, maxZoom: 1.25, duration: 250 });
  };

  const openStandard = (n: FNode) => {
    if (n.type !== "sheet") return;
    const node = (n.data as { node: GraphNode }).node;
    if (view === "overview" && node.label === "Standard") {
      setOpenStd(node);
      select(null);
    }
  };

  const switchView = (v: GraphView) => {
    setView(v);
    setLegendOpen(v === "answer");
    if (v !== "overview") setOpenStd(null);
  };

  const empty =
    view === "answer" && !answerGraph
      ? answers.length
        ? "The latest answer didn't use any records, so there is no graph for it. Ask about cement, steel or gold to see one."
        : "No answer yet. Ask a question on the Analyze tab and the records it used will appear here."
      : view === "session" && !sessionGraph?.nodes.length
        ? "This conversation hasn't used any records yet."
        : null;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex h-12 shrink-0 items-center gap-4 border-b border-rule bg-surface px-6">
        <Segmented<GraphView>
          label="Which graph to show"
          value={view}
          onChange={switchView}
          options={[
            { value: "answer", label: "This answer", disabled: !answers.length },
            { value: "session", label: "Conversation", disabled: !answers.length },
            { value: "overview", label: "All standards" },
          ]}
        />
        {view === "session" && questionsInSession.length > 0 && (
          <div className="flex items-center gap-1" role="group" aria-label="Show one question's records">
            <span className="kicker mr-1">Question</span>
            {[null, ...questionsInSession].map((q) => (
              <button
                key={q ?? "all"}
                type="button"
                aria-pressed={qFilter === q}
                onClick={() => setQFilter(q)}
                className={cn(
                  "h-7 min-w-8 rounded-[4px] border px-2 text-meta",
                  qFilter === q ? "border-brand bg-brand text-paper" : "border-rule bg-surface text-ink hover:border-control",
                )}
              >
                {q === null ? "All" : `Q${q}`}
              </button>
            ))}
          </div>
        )}
        {view === "answer" && answer && answers.length > 1 && (
          <span className="text-meta text-muted">
            Showing Q{answer.card.question_n ?? "?"}: <span className="text-ink">{answer.card.question}</span>
          </span>
        )}
        {view === "overview" && openStd && (
          <nav aria-label="Breadcrumb" className="flex items-center gap-1 text-ui">
            <button type="button" className="link flex items-center gap-0.5 text-ink" onClick={() => setOpenStd(null)}>
              <ChevronLeft className="size-4" aria-hidden /> All standards
            </button>
            <span className="text-muted">/</span>
            <span className="ident text-ink">{isNumberOf(openStd)}</span>
            <span className="text-muted">· {openStd.title}</span>
          </nav>
        )}
        <div className="relative ml-auto w-72">
          <Search aria-hidden className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted" strokeWidth={1.75} />
          <input
            type="search"
            value={term}
            onChange={(e) => setTerm(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && matches[0]) goTo(matches[0].id, matches[0].node.title);
              if (e.key === "Escape") setTerm("");
            }}
            placeholder="Find in this graph (IS 1786, Fe 500D…)"
            aria-label="Find a record in this graph"
            className="h-8 w-full rounded-[4px] border border-control bg-surface pr-2 pl-8 text-ui placeholder:text-muted focus-visible:outline-2"
          />
          {matches.length > 0 && (
            <ul className="absolute top-9 right-0 left-0 z-20 animate-fade-in overflow-hidden rounded-[12px] border border-rule bg-surface shadow-float" role="listbox" aria-label="Matching records">
              {matches.map((m) => (
                <li key={m.id}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={false}
                    onClick={() => goTo(m.id, m.node.title)}
                    className="flex w-full items-baseline gap-2 px-3 py-1.5 text-left text-meta hover:bg-sunk"
                  >
                    <span aria-hidden className={cn("size-2 shrink-0 rounded-[1px]", FAM[familyOfId(m.id, known)].solidBg)} />
                    <span className="truncate">{m.node.title}</span>
                    {isNumberOf(m.node) && <span className="ident ml-auto shrink-0 text-muted">{isNumberOf(m.node)}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="relative min-h-0 flex-1">
        {shown && !empty && (
          <div key={`${view}:${openStd?.id ?? ""}`} className="h-full animate-fade-in">
          <GraphCanvas
            nodes={shown.nodes}
            edges={shown.edges}
            minimap={view !== "answer"}
            onSelect={(n) => select({ id: n.id, title: (n.data as { node?: GraphNode }).node?.title })}
            onOpen={openStandard}
            focusIds={focusIds}
            backLabel={view === "session" ? `Back to Q${qFilter}` : "Back to answer"}
            ariaLabel={view === "answer" ? "Graph of the records this answer used" : view === "session" ? "Graph of every record this conversation used" : "Overview of every standard, grade and order"}
          />
          </div>
        )}
        {empty && (
          <div className="grid h-full place-items-center p-8">
            <div className="max-w-md text-center">
              <p className="text-prose text-ink">{empty}</p>
              {!answers.length && (
                <button type="button" className="link mt-3 text-ui" onClick={() => setTab("analyze")}>
                  Go to Analyze
                </button>
              )}
              <p className="mt-2 text-meta text-muted">
                Or open <button type="button" className="link" onClick={() => switchView("overview")}>All standards</button> to explore the whole knowledge graph.
              </p>
            </div>
          </div>
        )}
        {!empty && (loading || error) && (
          <div className="absolute inset-0 grid place-items-center bg-paper/70" role="status">
            <p className={cn("rounded-[4px] border border-rule bg-surface px-3 py-2 text-ui", error ? "text-ink" : "text-muted")}>
              {error ?? (openStd ? `Opening ${isNumberOf(openStd)}…` : "Arranging the graph…")}
            </p>
          </div>
        )}

        {/* legend doubles as a filter */}
        {!empty && shown && !legendOpen && (
          <button
            type="button"
            onClick={() => setLegendOpen(true)}
            aria-expanded={false}
            className="absolute bottom-16 left-4 z-10 flex h-8 animate-fade-in items-center gap-2 rounded-full border border-rule bg-surface px-3 text-ui text-ink shadow-float hover:border-control"
          >
            <span aria-hidden className="flex gap-0.5">
              {FAMILIES.map((f) => (
                <span key={f} className={cn("size-2 rounded-full", FAM[f].solidBg)} />
              ))}
            </span>
            Legend{hiddenFam.size ? ` · ${hiddenFam.size} hidden` : ""}
          </button>
        )}
        {!empty && shown && legendOpen && (
          <div className="absolute top-4 left-4 w-56 animate-fade-in rounded-[12px] border border-rule bg-surface p-3 shadow-float" role="group" aria-label="Legend and filter">
            <div className="mb-2 flex items-center justify-between">
              <span className="kicker">Legend · click to hide</span>
              <button
                type="button"
                onClick={() => setLegendOpen(false)}
                aria-expanded={true}
                aria-label="Fold the legend"
                className="grid size-6 place-items-center rounded-full text-muted hover:bg-sunk hover:text-ink"
              >
                <X className="size-3.5" />
              </button>
            </div>
            <ul className="space-y-1">
              {FAMILIES.map((f) => {
                const off = hiddenFam.has(f);
                return (
                  <li key={f}>
                    <button
                      type="button"
                      aria-pressed={!off}
                      onClick={() =>
                        setHiddenFam((s) => {
                          const n = new Set(s);
                          if (n.has(f)) n.delete(f);
                          else n.add(f);
                          return n;
                        })
                      }
                      className={cn("flex w-full items-center gap-2 rounded-[2px] px-1 py-0.5 text-left text-meta hover:bg-sunk", off && "text-muted line-through")}
                    >
                      <span aria-hidden className={cn("size-3 rounded-[2px] border", FAM[f].fill, FAM[f].border, off && "opacity-40")} />
                      {FAMILY_NAME[f]}
                    </button>
                  </li>
                );
              })}
            </ul>
            <div className="mt-3 space-y-1 border-t border-rule pt-2 text-[11.5px] leading-[16px] text-muted">
              {view !== "overview" ? (
                <>
                  <LegendRow sample="shadow-[0_0_0_2px_var(--color-paper),0_0_0_4px_var(--color-ink)] border border-rule-strong">You asked about it</LegendRow>
                  <LegendRow sample="border-2 border-ink">Used in the answer</LegendRow>
                  <LegendRow sample="border border-rule-strong opacity-60">Nearby, for context</LegendRow>
                </>
              ) : (
                <p>{openStd ? "Click a requirement line to see its values." : "Double-click a standard to open its requirement lines."}</p>
              )}
              <LegendRow sample="hatch border border-dashed border-ink">Not yet confirmed</LegendRow>
            </div>
          </div>
        )}

        {panel.render && panelSel && (
          <aside
            className={cn("absolute top-0 right-0 bottom-0 z-10 w-[380px] overflow-y-auto border-l border-rule bg-surface p-5 shadow-float", panel.leaving ? "animate-slide-out-right" : "animate-slide-in-right")}
            aria-label="Record details"
          >
            <button
              type="button"
              onClick={() => select(null)}
              className="absolute top-3 right-3 grid size-8 place-items-center rounded-[4px] text-muted hover:bg-sunk hover:text-ink"
              aria-label="Close record details"
            >
              <X className="size-4" />
            </button>
            <RecordDetails
              key={panelSel.id}
              id={panelSel.id}
              family={familyOfId(panelSel.id, known)}
              viewNode={selNode}
              fallbackTitle={panelSel.title}
              actions={
                view === "overview" && !openStd && selNode?.label === "Standard" && (selNode.hidden_children ?? 0) > 0 ? (
                  <button
                    type="button"
                    onClick={() => {
                      setOpenStd(selNode);
                      select(null);
                    }}
                    className="h-8 rounded-[4px] bg-brand px-3 text-ui font-medium text-paper hover:bg-brand-hover"
                  >
                    Open its {selNode.hidden_children} requirement lines
                  </button>
                ) : null
              }
            />
          </aside>
        )}
      </div>
    </div>
  );
}

function LegendRow({ sample, children }: { sample: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span aria-hidden className={cn("h-3 w-5 shrink-0 rounded-[2px] bg-surface", sample)} />
      {children}
    </div>
  );
}
