// The window: top bar + two tabs (D-77). Tabs live in the URL hash (#/analyze, #/graph) for deep links.
import { lazy, Suspense, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";
import { AnalyzeTab } from "@/components/AnalyzeTab";
import { HistoryDrawer } from "@/components/HistoryDrawer";
import { StartingScreen } from "@/components/StartingScreen";
import { TopBar } from "@/components/TopBar";
import { useOverview } from "@/graph/useOverview";
import { useApp } from "@/state/store";

const GraphTab = lazy(() => import("@/components/GraphTab").then((m) => ({ default: m.GraphTab })));

export function App() {
  const tab = useApp((s) => s.tab);
  const phase = useApp((s) => s.ask.phase);
  const dispatch = useApp((s) => s.dispatch);
  const [wasReady, setWasReady] = useState(false);
  const health = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    refetchInterval: (q) => (q.state.data?.ok && phase !== "not_ready" ? false : 3000),
    retry: false,
  });
  const ready = !!health.data?.ok;
  useEffect(() => {
    if (ready) setWasReady(true);
  }, [ready]);
  // after a 503, poll again and leave the not-ready state once healthy
  useEffect(() => {
    if (phase === "not_ready") void health.refetch();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase]);
  useEffect(() => {
    if (ready && phase === "not_ready" && health.dataUpdatedAt) dispatch({ type: "stopped" });
  }, [ready, phase, health.dataUpdatedAt, dispatch]);
  useOverview(); // warm the overview: families for the card's source rows, and the graph tab

  const starting = (!ready && !wasReady) || phase === "not_ready" || (!ready && health.isError);
  return (
    <div className="flex min-h-screen flex-col">
      <TopBar />
      {starting ? (
        <StartingScreen health={health.data} unreachable={health.isError} />
      ) : (
        <main className="flex-1">
          <div id="panel-analyze" role="tabpanel" aria-labelledby="tab-analyze" hidden={tab !== "analyze"} className="animate-fade-in">
            <AnalyzeTab />
          </div>
          <div id="panel-graph" role="tabpanel" aria-labelledby="tab-graph" hidden={tab !== "graph"} className="h-[calc(100vh-48px)] animate-fade-in overflow-hidden">
            {tab === "graph" && (
              <Suspense fallback={<p className="p-8 text-ui text-muted">Loading the graph…</p>}>
                <GraphTab />
              </Suspense>
            )}
          </div>
        </main>
      )}
      <HistoryDrawer />
    </div>
  );
}
