// API graph → positioned React Flow nodes and edges, for the three views (D-97) and a standard's drill-down (D-86).
import type { Edge, Node } from "@xyflow/react";
import type { ExpandResult, Graph, GraphEdge, GraphNode, OverviewGraph } from "@/api/types";
import { bounds, layout, type LayoutNode, type Placed } from "./layout";
import {
  COLUMN,
  FAMILY_NAME,
  SIZE,
  familyMap,
  groupHeight,
  isNumberOf,
  splitRequirement,
  type Family,
} from "./model";

export interface SheetData extends Record<string, unknown> {
  node: GraphNode;
  family: Family;
  isNumber: string | null;
  questions?: number[];
  showQuestions?: boolean;
  farLabel?: boolean; // keep a readable name when zoomed out (few records on screen)
}

export interface GroupRow {
  id: string;
  text: string;
  sub?: string;
  section?: string;
  flagged?: boolean;
}
export interface GroupData extends Record<string, unknown> {
  title: string;
  headId?: string; // the header opens this record (a grade)
  subtitle: string;
  family: Family;
  rows: GroupRow[];
  memberIds: string[];
}

export interface RegionData extends Record<string, unknown> {
  family: Family;
  title: string;
  count: number;
  unit?: string;
}

export interface SheetEdgeData extends Record<string, unknown> {
  label: string;
  rel: string;
  highlight: boolean;
  questions?: number[];
  props?: GraphEdge["props"];
  count: number;
}

export type FNode = Node<SheetData, "sheet"> | Node<GroupData, "group"> | Node<RegionData, "region">;
export type FEdge = Edge<SheetEdgeData, "sheet">;
export interface Built {
  nodes: FNode[];
  edges: FEdge[];
}

const ROLE_ORDER = { named: 0, cited: 1, link: 2, overview: 2, context: 3 } as const;

function sheetLayoutNode(n: GraphNode, i: number): LayoutNode {
  const s = SIZE[n.label];
  return { id: n.id, w: s.w, h: s.h, column: COLUMN[n.label], order: ROLE_ORDER[n.role] * 10000 + (n.questions?.[0] ?? 0) * 1000 + i };
}

function toEdges(edges: GraphEdge[], remap?: Map<string, string>, keep?: Set<string>): FEdge[] {
  const merged = new Map<string, FEdge>();
  for (const e of edges) {
    const from = remap?.get(e.from) ?? e.from;
    const to = remap?.get(e.to) ?? e.to;
    if (from === to || (keep && (!keep.has(from) || !keep.has(to)))) continue;
    const id = `${from}|${e.label}|${to}`;
    const prev = merged.get(id);
    if (prev) {
      prev.data!.count += 1;
      continue;
    }
    merged.set(id, {
      id,
      source: from,
      target: to,
      type: "sheet",
      data: { label: e.label, rel: e.rel, highlight: false, questions: e.questions, props: e.props, count: 1 },
    });
  }
  return [...merged.values()];
}

/** "This answer" and "Conversation": every node drawn on its own. */
export async function buildAnswer(g: Graph, known?: Map<string, Family>, opts?: { showQuestions?: boolean }): Promise<Built> {
  const fam = familyMap(g, known);
  const lnodes = g.nodes.map(sheetLayoutNode);
  const pos = await layout(lnodes, g.edges.map((e) => ({ id: e.id, from: e.from, to: e.to })));
  const highlighted = new Set(g.nodes.filter((n) => n.highlight).map((n) => n.id));
  const nodes: FNode[] = g.nodes.map((n) => ({
    id: n.id,
    type: "sheet",
    position: pos.get(n.id) ?? { x: 0, y: 0 },
    width: SIZE[n.label].w,
    height: SIZE[n.label].h,
    data: { node: n, family: fam.get(n.id) ?? "other", isNumber: isNumberOf(n), questions: n.questions, showQuestions: opts?.showQuestions },
  }));
  const edges = toEdges(g.edges).map((e) => {
    e.data!.highlight = highlighted.has(e.source) && highlighted.has(e.target);
    return e;
  });
  return { nodes, edges };
}

/** Group member nodes into list cards (entries and rules per order; requirement lines per grade). */
function groupCard(id: string, title: string, subtitle: string, family: Family, members: GraphNode[], section?: (n: GraphNode) => string): Node<GroupData, "group"> {
  const rows: GroupRow[] = members
    .map((m) => {
      if (m.label === "Requirement") {
        const { name, limit } = splitRequirement(m.title);
        return { id: m.id, text: name, sub: limit, section: section?.(m), flagged: m.flagged };
      }
      return { id: m.id, text: m.title, section: section?.(m), flagged: m.flagged };
    })
    .sort((a, b) => (a.section ?? "").localeCompare(b.section ?? "") || a.text.localeCompare(b.text, "en", { numeric: true }));
  return {
    id,
    type: "group",
    position: { x: 0, y: 0 },
    width: SIZE.group.w,
    height: groupHeight(rows.length),
    data: { title, subtitle, family, rows, memberIds: members.map((m) => m.id) },
  };
}

const REGION_PAD = 28;
const REGION_HEAD = 56;
const OVERVIEW_HEAD = 140; // room for the family title, which counter-scales when zoomed out

/** "All standards": four family regions, entries and rules folded into cards per order. */
export async function buildOverview(ov: OverviewGraph): Promise<Built> {
  const fam = familyMap(ov);
  const byId = new Map(ov.nodes.map((n) => [n.id, n]));
  const remap = new Map<string, string>();
  const groups = new Map<string, { reg: GraphNode; kind: "entries" | "rules"; members: GraphNode[] }>();
  for (const e of ov.edges) {
    const a = byId.get(e.from);
    const b = byId.get(e.to);
    if (!a || !b) continue;
    let reg: GraphNode | undefined, member: GraphNode | undefined, kind: "entries" | "rules" | undefined;
    if (e.label === "entry of" && a.label === "RegulationItem" && b.label === "Regulation") [reg, member, kind] = [b, a, "entries"];
    if (e.label === "contains rule" && a.label === "Regulation" && b.label === "Provision") [reg, member, kind] = [a, b, "rules"];
    if (!reg || !member || !kind || remap.has(member.id)) continue;
    const gid = `group:${kind}:${reg.id}`;
    if (!groups.has(gid)) groups.set(gid, { reg, kind, members: [] });
    groups.get(gid)!.members.push(member);
    remap.set(member.id, gid);
  }

  const singles = ov.nodes.filter((n) => !remap.has(n.id));
  const groupNodes = [...groups.entries()].map(([gid, g]) =>
    groupCard(gid, g.kind === "entries" ? `${g.members.length} ${g.members.length === 1 ? "product" : "products"}` : `${g.members.length} ${g.members.length === 1 ? "rule" : "rules"}`, g.reg.title, "law", g.members),
  );
  const keepIds = new Set([...singles.map((n) => n.id), ...groupNodes.map((n) => n.id)]);
  const edges = toEdges(ov.edges, remap, keepIds);

  // lay out each family region on its own, then place the regions
  const order: Family[] = ["law", "cement", "steel", "gold", "other"];
  const regions: { family: Family; lnodes: LayoutNode[]; pos: Map<string, Placed>; box: ReturnType<typeof bounds> }[] = [];
  for (const f of order) {
    const members = singles.filter((n) => fam.get(n.id) === f);
    const lnodes: LayoutNode[] = members.map((n, i) => ({ ...sheetLayoutNode(n, i), order: i }));
    if (f === "law")
      for (const g of groupNodes) lnodes.push({ id: g.id, w: g.width!, h: g.height!, column: 1, order: lnodes.length });
    if (!lnodes.length) continue;
    const ids = new Set(lnodes.map((n) => n.id));
    const regionEdges = edges.filter((e) => ids.has(e.source) && ids.has(e.target)).map((e) => ({ id: e.id, from: e.source, to: e.target }));
    // records with no links between them (shared test methods): a compact grid, not a tall column
    let pos: Map<string, Placed>;
    if (!regionEdges.length) {
      pos = new Map();
      const cols = Math.ceil(Math.sqrt(lnodes.length * 1.5));
      lnodes.forEach((n, i) => pos.set(n.id, { x: (i % cols) * (n.w + 60), y: Math.floor(i / cols) * (n.h + 40) }));
    } else {
      // wider gaps than answer graphs: zoomed-out labels need room (semantic zoom)
      pos = await layout(lnodes, regionEdges, { layers: 250, nodes: 34, components: 110 });
    }
    regions.push({ family: f, lnodes, pos, box: bounds(lnodes, pos) });
  }

  // law on the left, product families stacked on the right
  const nodes: FNode[] = [];
  const law = regions.find((r) => r.family === "law");
  const products = regions.filter((r) => r.family !== "law");
  const place = (r: (typeof regions)[number], ox: number, oy: number) => {
    const w = r.box.w + REGION_PAD * 2;
    const h = r.box.h + REGION_PAD * 2 + OVERVIEW_HEAD;
    nodes.push({
      id: `region:${r.family}`,
      type: "region",
      position: { x: ox, y: oy },
      width: w,
      height: h,
      selectable: false,
      focusable: false,
      zIndex: -1,
      data: { family: r.family, title: r.family === "other" ? "Shared test methods" : FAMILY_NAME[r.family], count: r.lnodes.length },
    });
    for (const ln of r.lnodes) {
      const p = r.pos.get(ln.id)!;
      const position = { x: ox + REGION_PAD + p.x - r.box.x, y: oy + OVERVIEW_HEAD + REGION_PAD + p.y - r.box.y };
      const g = groupNodes.find((x) => x.id === ln.id);
      if (g) nodes.push({ ...g, position, zIndex: 2 });
      else {
        const n = byId.get(ln.id)!;
        nodes.push({
          id: n.id,
          type: "sheet",
          position,
          width: ln.w,
          height: ln.h,
          data: { node: n, family: r.family, isNumber: isNumberOf(n) },
          zIndex: n.label === "Standard" || n.label === "Regulation" ? 3 : 1, // names above the dots
        });
      }
    }
    return { w, h };
  };
  // pack regions into rows (in order: laws, cement, steel, gold, shared) so the whole fits a landscape screen
  const GAP = 64;
  const ordered = [...(law ? [law] : []), ...products];
  const dims = ordered.map((r) => ({ w: r.box.w + REGION_PAD * 2, h: r.box.h + REGION_PAD * 2 + OVERVIEW_HEAD }));
  const TARGET = 1.75;
  let best: number[][] = [ordered.map((_, i) => i)];
  let bestScore = Infinity;
  const n = ordered.length;
  // every way to cut the ordered list into up to 3 rows
  for (let a = 1; a <= n; a++)
    for (let b = a; b <= n; b++) {
      const rows = [ordered.map((_, i) => i).slice(0, a), ordered.map((_, i) => i).slice(a, b), ordered.map((_, i) => i).slice(b)].filter((r) => r.length);
      const W = Math.max(...rows.map((r) => r.reduce((s, i) => s + dims[i].w, 0) + GAP * (r.length - 1)));
      const H = rows.reduce((s, r) => s + Math.max(...r.map((i) => dims[i].h)), 0) + GAP * (rows.length - 1);
      const score = Math.abs(Math.log(W / H / TARGET));
      if (score < bestScore) [bestScore, best] = [score, rows];
    }
  let y = 0;
  for (const row of best) {
    let x = 0;
    let rowH = 0;
    for (const i of row) {
      const d = place(ordered[i], x, y);
      x += d.w + GAP;
      rowH = Math.max(rowH, d.h);
    }
    y += rowH + GAP;
  }
  return { nodes, edges };
}

/**
 * A standard opened from the overview: on the left the standard with its amendments, tests and order entry
 * (laid out by ELK); on the right a grid of requirement cards, one per grade (the grade is the card's header)
 * plus one per group for lines that apply to all grades.
 */
export async function buildStandard(std: GraphNode, ex: ExpandResult, known: Map<string, Family>): Promise<Built> {
  const family = known.get(std.id) ?? "other";
  const all = [std, ...ex.nodes.filter((n) => n.id !== std.id)];
  const reqs = all.filter((n) => n.label === "Requirement");
  const grades = all.filter((n) => n.label === "Grade");
  const singles = all.filter((n) => n.label !== "Requirement" && n.label !== "Grade");
  const gradeIds = new Set(grades.map((n) => n.id));

  const buckets = new Map<string, GraphNode[]>();
  for (const g of grades) buckets.set(g.id, []);
  for (const r of reqs) {
    const gid = (r.data as { grade_id?: string }).grade_id;
    const key = gid && gradeIds.has(gid) ? gid : `general:${(r.data as { group?: string }).group ?? "other"}`;
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key)!.push(r);
  }
  const prettyGroup = (g: string) => g.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
  const code = (t: string) => t.replace(/\s*\(IS [^)]*\)$/, "");
  const cards: Node<GroupData, "group">[] = [];
  const general = [...buckets.keys()].filter((k) => k.startsWith("general:")).sort();
  const graded = grades.map((g) => g.id).sort((a, b) => a.localeCompare(b, "en", { numeric: true }));
  for (const key of [...general, ...graded]) {
    const members = buckets.get(key)!;
    const cid = `group:req:${key}`;
    if (key.startsWith("general:")) {
      cards.push(groupCard(cid, `${prettyGroup(key.slice(8))} · all grades`, `${members.length} lines`, family, members));
    } else {
      const grade = grades.find((n) => n.id === key)!;
      const c = groupCard(cid, code(grade.title), `${members.length} lines`, family, members, (m) => prettyGroup(String((m.data as { group?: string }).group ?? "other")));
      c.data.headId = grade.id;
      cards.push(c);
    }
  }

  // left: the standard and its direct records
  const fam = familyMap({ nodes: singles, edges: ex.edges }, known);
  const ids = new Set(singles.map((n) => n.id));
  const lnodes: LayoutNode[] = singles.map((n, i) => ({ ...sheetLayoutNode(n, i), order: i }));
  const leftEdges = toEdges(ex.edges, undefined, ids).filter((e) => e.data!.label !== "part of");
  const pos = await layout(lnodes, leftEdges.map((e) => ({ id: e.id, from: e.source, to: e.target })));
  const left = bounds(lnodes, pos);

  // right: a grid of cards
  const cols = Math.max(3, Math.ceil(Math.sqrt(cards.length * 1.4)));
  const GAP = 20;
  const gx = left.x + left.w + 160;
  const gridW = cols * SIZE.group.w + (cols - 1) * GAP;
  const rows: Node<GroupData, "group">[][] = [];
  cards.forEach((c, i) => (rows[Math.floor(i / cols)] ??= []).push(c));
  const placedCards: FNode[] = [];
  let y = REGION_HEAD + REGION_PAD;
  const top = left.y + left.h / 2 - 200;
  for (const row of rows) {
    row.forEach((c, i) => placedCards.push({ ...c, position: { x: gx + REGION_PAD + i * (SIZE.group.w + GAP), y: top + y } }));
    y += Math.max(...row.map((c) => c.height!)) + GAP;
  }
  const region: FNode = {
    id: "region:requirements",
    type: "region",
    position: { x: gx, y: top },
    width: gridW + REGION_PAD * 2,
    height: y - GAP + REGION_PAD,
    selectable: false,
    focusable: false,
    zIndex: -1,
    data: { family, title: `Requirement lines`, count: reqs.length, unit: "lines" },
  };
  const nodes: FNode[] = [
    region,
    ...singles.map(
      (n): FNode => ({
        id: n.id,
        type: "sheet",
        position: pos.get(n.id) ?? { x: 0, y: 0 },
        width: SIZE[n.label].w,
        height: SIZE[n.label].h,
        data: { node: n, family: fam.get(n.id) ?? family, isNumber: isNumberOf(n), farLabel: true },
      }),
    ),
    ...placedCards,
  ];
  const edges: FEdge[] = [
    ...leftEdges,
    { id: `${std.id}>region`, source: std.id, target: region.id, type: "sheet", data: { label: `has ${grades.length} grades and ${reqs.length} requirement lines`, rel: "HAS_REQUIREMENT", highlight: true, count: 1 } },
  ];
  return { nodes, edges };
}

/** Family of every overview node, for answer graphs whose standard is not among their nodes. */
export function knownFamilies(ov: OverviewGraph | undefined): Map<string, Family> {
  return ov ? familyMap(ov) : new Map();
}
