// Which nodes and edges stay at full strength (hover, question filter, citation hover). Everything else fades;
// nothing is hidden (fade, don't hide). Nodes subscribe with a boolean selector so only changed nodes re-render.
import { create } from "zustand";
import type { FEdge } from "./build";

interface FocusState {
  hovered: string | null;
  base: Set<string> | null; // from the question filter; null = everything
  focus: Set<string> | null; // what is bright right now
  edgesByNode: Map<string, FEdge[]>;
  setEdges: (edges: FEdge[]) => void;
  hover: (id: string | null) => void;
  setBase: (ids: Set<string> | null) => void;
}

function compute(hovered: string | null, base: Set<string> | null, edgesByNode: Map<string, FEdge[]>): Set<string> | null {
  if (!hovered) return base;
  const s = new Set<string>([hovered]);
  for (const e of edgesByNode.get(hovered) ?? []) {
    s.add(e.id);
    s.add(e.source);
    s.add(e.target);
  }
  return s;
}

export const useFocus = create<FocusState>((set, get) => ({
  hovered: null,
  base: null,
  focus: null,
  edgesByNode: new Map(),
  setEdges: (edges) => {
    const m = new Map<string, FEdge[]>();
    for (const e of edges) {
      if (!m.has(e.source)) m.set(e.source, []);
      if (!m.has(e.target)) m.set(e.target, []);
      m.get(e.source)!.push(e);
      m.get(e.target)!.push(e);
    }
    set({ edgesByNode: m, hovered: null, focus: get().base });
  },
  hover: (id) => set((s) => ({ hovered: id, focus: compute(id, s.base, s.edgesByNode) })),
  setBase: (ids) => set((s) => ({ base: ids, focus: compute(s.hovered, ids, s.edgesByNode) })),
}));

export const useDimmed = (id: string) => useFocus((s) => s.focus !== null && !s.focus.has(id));
export const useLit = (id: string) => useFocus((s) => s.focus !== null && s.focus.has(id) && s.hovered !== null);
