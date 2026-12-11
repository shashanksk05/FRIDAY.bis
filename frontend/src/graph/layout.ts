// Layout with ELK "layered", run in a Web Worker so big graphs never freeze the page.
// Nodes are pinned to their type column (partitioning), so every graph reads Regulation → … → Test left to right.
import ELK, { type ElkNode, type ElkExtendedEdge } from "elkjs/lib/elk-api";
import elkWorkerUrl from "elkjs/lib/elk-worker.min.js?url";

export interface LayoutNode {
  id: string;
  w: number;
  h: number;
  column: number;
  order: number; // model order inside a column: lower first (named/cited before context)
}
export interface LayoutEdge {
  id: string;
  from: string;
  to: string;
}
export interface Placed {
  x: number;
  y: number;
}

let elk: InstanceType<typeof ELK> | null = null;
const engine = () => (elk ??= new ELK({ workerUrl: elkWorkerUrl }));

const OPTIONS: Record<string, string> = {
  "elk.algorithm": "layered",
  "elk.direction": "RIGHT",
  "elk.partitioning.activate": "true",
  "elk.layered.spacing.nodeNodeBetweenLayers": "88",
  "elk.spacing.nodeNode": "20",
  "elk.layered.spacing.edgeNodeBetweenLayers": "24",
  "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
  "elk.layered.crossingMinimization.forceNodeModelOrder": "false",
  "elk.layered.nodePlacement.strategy": "BRANDES_KOEPF",
  "elk.separateConnectedComponents": "true",
  "elk.spacing.componentComponent": "40",
  "elk.edgeRouting": "SPLINES",
};

/** Place nodes. Edges are oriented from the lower to the higher column for layout only. */
export async function layout(nodes: LayoutNode[], edges: LayoutEdge[], spacing?: { layers?: number; nodes?: number; components?: number }): Promise<Map<string, Placed>> {
  const ids = new Set(nodes.map((n) => n.id));
  const col = new Map(nodes.map((n) => [n.id, n.column]));
  const sorted = [...nodes].sort((a, b) => a.column - b.column || a.order - b.order);
  const seen = new Set<string>();
  const elkEdges: ElkExtendedEdge[] = [];
  for (const e of edges) {
    if (!ids.has(e.from) || !ids.has(e.to) || e.from === e.to) continue;
    const flip = (col.get(e.from) ?? 0) > (col.get(e.to) ?? 0);
    const [s, t] = flip ? [e.to, e.from] : [e.from, e.to];
    const key = `${s}>${t}`;
    if (seen.has(key)) continue;
    seen.add(key);
    elkEdges.push({ id: e.id, sources: [s], targets: [t] });
  }
  const graph: ElkNode = {
    id: "root",
    layoutOptions: {
      ...OPTIONS,
      ...(spacing?.layers ? { "elk.layered.spacing.nodeNodeBetweenLayers": String(spacing.layers) } : {}),
      ...(spacing?.nodes ? { "elk.spacing.nodeNode": String(spacing.nodes) } : {}),
      ...(spacing?.components ? { "elk.spacing.componentComponent": String(spacing.components) } : {}),
    },
    children: sorted.map((n) => ({
      id: n.id,
      width: n.w,
      height: n.h,
      layoutOptions: { "elk.partitioning.partition": String(n.column) },
    })),
    edges: elkEdges,
  };
  const out = await engine().layout(graph);
  const pos = new Map<string, Placed>();
  for (const c of out.children ?? []) pos.set(c.id, { x: c.x ?? 0, y: c.y ?? 0 });
  return pos;
}

/** Bounding box of placed nodes. */
export function bounds(nodes: LayoutNode[], pos: Map<string, Placed>) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const n of nodes) {
    const p = pos.get(n.id);
    if (!p) continue;
    x0 = Math.min(x0, p.x); y0 = Math.min(y0, p.y);
    x1 = Math.max(x1, p.x + n.w); y1 = Math.max(y1, p.y + n.h);
  }
  if (!Number.isFinite(x0)) return { x: 0, y: 0, w: 0, h: 0 };
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}
