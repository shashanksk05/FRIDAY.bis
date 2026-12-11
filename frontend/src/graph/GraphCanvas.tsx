// React Flow canvas shared by all graph views. Read-only: nodes can't be dragged or connected (D-78);
// every action has a button, so nothing needs dragging (WCAG 2.5.7).
import { useCallback, useEffect, useMemo, useRef } from "react";
import { MiniMap, ReactFlow, useReactFlow, type NodeMouseHandler } from "@xyflow/react";
import { Crosshair, Maximize, Minus, Plus } from "lucide-react";
import type { FEdge, FNode } from "./build";
import { FAM } from "./familyStyle";
import { useFocus } from "./focus";
import { GroupNode } from "./nodes/GroupNode";
import { RegionNode } from "./nodes/RegionNode";
import { SheetNode } from "./nodes/SheetNode";
import { SheetEdge } from "./SheetEdge";

const nodeTypes = { sheet: SheetNode, group: GroupNode, region: RegionNode };
const edgeTypes = { sheet: SheetEdge };
const FIT = { padding: 0.12, maxZoom: 1.25, duration: 0 };

export function GraphCanvas({
  nodes,
  edges,
  minimap,
  onSelect,
  onOpen,
  focusIds,
  backLabel,
  ariaLabel,
}: {
  nodes: FNode[];
  edges: FEdge[];
  minimap?: boolean;
  onSelect: (n: FNode) => void;
  onOpen?: (n: FNode) => void; // double click / Enter on a standard in the overview
  focusIds?: string[]; // "Back to answer" fits these
  backLabel?: string;
  ariaLabel: string;
}) {
  const rf = useReactFlow();
  // the zoom level as a CSS variable (--z): far-away labels counter-scale to stay readable (semantic zoom)
  const wrap = useRef<HTMLDivElement>(null);
  const setZoomVar = useCallback((z: number) => wrap.current?.style.setProperty("--z", String(z)), []);
  const setEdges = useFocus((s) => s.setEdges);
  const hover = useFocus((s) => s.hover);

  useEffect(() => setEdges(edges), [edges, setEdges]);
  useEffect(() => {
    const t = requestAnimationFrame(() => void rf.fitView(FIT).then(() => setZoomVar(rf.getZoom())));
    return () => cancelAnimationFrame(t);
  }, [nodes, rf, setZoomVar]);

  const click: NodeMouseHandler<FNode> = useCallback((_, n) => n.type !== "region" && n.type !== "group" && onSelect(n), [onSelect]);
  const dbl: NodeMouseHandler<FNode> = useCallback((_, n) => onOpen?.(n), [onOpen]);
  const enter: NodeMouseHandler<FNode> = useCallback((_, n) => n.type === "sheet" && hover(n.id), [hover]);
  const leave = useCallback(() => hover(null), [hover]);

  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const el = (e.target as HTMLElement).closest(".react-flow__node") as HTMLElement | null;
    const n = el?.dataset.id ? byId.get(el.dataset.id) : undefined;
    if (!n || n.type !== "sheet") return;
    e.preventDefault();
    onSelect(n);
  };

  const btn = "grid size-8 place-items-center rounded-[4px] border border-rule bg-surface text-ink hover:border-control";
  return (
    <div ref={wrap} className="relative h-full w-full" onKeyDown={onKeyDown}>
      <ReactFlow<FNode, FEdge>
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        onNodeClick={click}
        onNodeDoubleClick={dbl}
        onNodeMouseEnter={enter}
        onNodeMouseLeave={leave}
        onPaneClick={leave}
        onMove={(_, vp) => setZoomVar(vp.zoom)}
        onInit={(inst) => setZoomVar(inst.getZoom())}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable
        edgesFocusable={false}
        disableKeyboardA11y={false}
        zoomOnDoubleClick={false}
        minZoom={0.1}
        maxZoom={2}
        fitView
        fitViewOptions={FIT}
        proOptions={{ hideAttribution: true }}
        aria-label={ariaLabel}
      >
        {minimap && (
          <MiniMap<FNode>
            pannable
            zoomable
            position="bottom-right"
            nodeColor={(n) => (n.type === "region" ? "transparent" : FAM[(n.data as { family: keyof typeof FAM }).family]?.stroke ?? "#8a8178")}
            nodeStrokeWidth={0}
            maskColor="rgb(251 250 248 / 0.7)"
            ariaLabel="Overview map of the graph"
          />
        )}
      </ReactFlow>
      <div className="absolute bottom-4 left-4 flex items-center gap-1.5" role="toolbar" aria-label="Graph view controls">
        <button type="button" className={btn} onClick={() => void rf.zoomIn({ duration: 150 })} aria-label="Zoom in" title="Zoom in">
          <Plus className="size-4" strokeWidth={1.75} />
        </button>
        <button type="button" className={btn} onClick={() => void rf.zoomOut({ duration: 150 })} aria-label="Zoom out" title="Zoom out">
          <Minus className="size-4" strokeWidth={1.75} />
        </button>
        <button type="button" className={btn} onClick={() => void rf.fitView({ ...FIT, duration: 200 })} aria-label="Fit everything on screen" title="Fit">
          <Maximize className="size-4" strokeWidth={1.75} />
        </button>
        {focusIds && focusIds.length > 0 && (
          <button
            type="button"
            className="flex h-8 items-center gap-1.5 rounded-[4px] border border-rule bg-surface px-2.5 text-ui text-ink hover:border-control"
            onClick={() => void rf.fitView({ nodes: focusIds.map((id) => ({ id })), padding: 0.3, maxZoom: 1.25, duration: 250 })}
          >
            <Crosshair className="size-4" strokeWidth={1.75} aria-hidden />
            {backLabel ?? "Back to answer"}
          </button>
        )}
      </div>
    </div>
  );
}
