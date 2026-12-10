/* Deterministic, readable layout for the FRIDAY knowledge graph.
 *
 *   Standard (hub)  --specifies-->   Requirement groups  --> individual limits
 *                   --tested by-->   Test methods        --> IS 4031 (Part x) ...
 *                   --refers to-->   Related standards   --> IS 3535 ...
 *                   --applies to-->  Product
 *   Standard <-- dashed "shared test methods" link --> Standard
 *
 * Groups are collapsed until clicked, so the first view is a clean mind-map.
 * Pure functions only (no DOM, no imports at run time) so tests/layout_check.mjs can run it in Node.
 */
import type { Category, CategoryItem, GraphLink, GraphModel, GraphStandard } from '../types';

export const COLORS = {
  primary: '#115E59', primaryDark: '#0B3F3B', primaryTint: '#CCE7E4',
  secondary: '#475569', secondaryTint: '#E2E8F0', secondaryLine: '#94A3B8',
  tertiary: '#166534', tertiaryTint: '#D6F0DE', neutral: '#F8F9FA', ink: '#0F172A',
};
const X = { hub: 0, cat: 420, leaf: 840 };
// approximate node boxes, used for spacing and the overlap test
export const SIZE = { hub: [250, 70], product: [230, 52], cat: [210, 62], leaf: [250, 56] } as const;
const CAT_SLOT = 86, LEAF_STEP = 70, GAP = 110;
const FACE = 'Manrope, system-ui, Segoe UI, sans-serif';

const KEYWORDS: Record<string, RegExp> = {
  strength: /\b(strength|grade|mpa|compressive|33|43|53)\b/i,
  mechanical: /\b(yield|tensile|elongation|ductil\w*|mechanical|strength|grade|proof stress)\b/i,
  physical: /\b(fineness|soundness|setting|physical|blaine|turbidity|tds|ph|mass|weight|sizes?)\b/i,
  chemical: /\b(chemical|magnesia|mgo|chloride|c3a|sulphate|sulfate|ignition|sea|marine|coastal|carbon|sulphur|phosphorus)\b/i,
  toxic: /\b(toxic|arsenic|lead|cadmium|mercury|chromium|cyanide|pesticides?|heavy metals?)\b/i,
  composition: /\b(fly ash|slag|composition|blend|pozzolana)\b/i,
  testing: /\b(how often|frequency|frequently|every|weekly|monthly|daily|once)\b/i,
  marking: /\b(label\w*|marking|mark|shelf life|container|pouch|bottle|packaging)\b/i,
  tests: /\b(tests?|testing|methods?|sampling|how is|how are)\b/i,
  qco: /\b(qco|quality control order|mandatory|compulsory|legal|legally|allowed|permitted|sell|sale|purchase|buy|import\w*)\b/i,
  scheme: /\b(scheme|certif\w*|licen[cs]\w*|isi|apply|application|permission)\b/i,
  law: /\b(law|act|legal|penalt\w*|fine|punish\w*|jail|imprisonment|regulations?)\b/i,
  facts: /\b(fees?|validity|valid|renew\w*|penalt\w*|steps?|process|rules?|how)\b/i,
  covers: /\b(covers?|covered|which standards|list)\b/i,
  refs: /\b(refer|refers|related|reference|references)\b/i,
};

export type NodeMeta =
  | { type: 'hub'; std: GraphStandard; w: number; h: number }
  | { type: 'product'; std: GraphStandard; name: string; w: number; h: number }
  | { type: 'cat'; std: GraphStandard; cat: Category; open: boolean; key: string; w: number; h: number }
  | { type: 'leaf'; std: GraphStandard; cat: Category; item: CategoryItem; w: number; h: number };

// vis-network option objects are loosely typed on purpose: they are passed straight to the library.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type VisNode = { id: string; x: number; y: number; label: string; [k: string]: any };
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type VisEdge = { id: string; from: string; to: string; kind: string; link?: GraphLink; [k: string]: any };

export interface Layout {
  nodes: VisNode[];
  edges: VisEdge[];
  meta: Record<string, NodeMeta>;
  hubY: Record<string, number>;
  stats: { standards: number; nodes: number; edges: number };
}

export interface LayoutOptions {
  query?: string;
  autoExpand?: boolean;
  overrides?: Map<string, boolean>;
}

export function relevantKeys(query: string | undefined): Set<string> {
  const out = new Set<string>();
  for (const k of Object.keys(KEYWORDS)) if (KEYWORDS[k].test(query || '')) out.add(k);
  return out;
}

const clip = (s: string | undefined, n: number) => (s && s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s || '');
const NOUNS: Record<string, string> = { requirement: 'items', test: 'methods', ref: 'standards', legal: 'documents' };

function catStyle(kind: string) {
  if (kind === 'legal') return { bg: COLORS.primaryTint, border: COLORS.primary, text: COLORS.primaryDark };
  if (kind === 'requirement') return { bg: COLORS.tertiaryTint, border: COLORS.tertiary, text: '#14532D' };
  if (kind === 'test') return { bg: COLORS.secondaryTint, border: COLORS.secondary, text: '#1E293B' };
  return { bg: '#F1F5F9', border: COLORS.secondaryLine, text: '#334155' };
}

function nodeBase(extra: Partial<VisNode> & { id: string; x: number; y: number; label: string }): VisNode {
  return {
    shape: 'box', shapeProperties: { borderRadius: 18 }, margin: 12, borderWidth: 2,
    font: { face: FACE, multi: 'md', size: 13, color: COLORS.ink },
    shadow: { enabled: true, color: 'rgba(17,94,89,0.16)', size: 14, x: 0, y: 5 },
    ...extra,
  };
}

type Slot = { type: 'product'; name: string } | { type: 'cat'; c: Category; open: boolean };
type RawEdge = { from: string; to: string; kind: 'rel' | 'leaf' | 'link'; label?: string; title?: string; link?: GraphLink; arc?: boolean };

export function layout(model: GraphModel, opts: LayoutOptions = {}): Layout {
  const overrides = opts.overrides || new Map<string, boolean>();
  const want = opts.autoExpand ? relevantKeys(opts.query) : new Set<string>();
  const nodes: VisNode[] = [], edges: RawEdge[] = [], meta: Record<string, NodeMeta> = {};
  const hubY: Record<string, number> = {};
  let y = 0;

  const isOpen = (s: GraphStandard, c: Category) => {
    const key = s.id + '|' + c.key;
    return overrides.has(key) ? !!overrides.get(key) : s.highlight && want.has(c.key);
  };

  for (const s of model.standards) {
    const slots: Slot[] = [];
    s.products.slice(0, 1).forEach((p) => slots.push({ type: 'product', name: p }));
    s.categories.forEach((c) => slots.push({ type: 'cat', c, open: isOpen(s, c) }));
    const heights = slots.map((sl) => (sl.type === 'cat' && sl.open ? Math.max(CAT_SLOT, sl.c.items.length * LEAF_STEP) : CAT_SLOT));
    const total = heights.reduce((a, b) => a + b, 0);
    const hy = y + total / 2;
    hubY[s.id] = hy;

    const hubId = 'S:' + s.id;
    const hl = s.highlight;
    nodes.push(nodeBase({
      id: hubId, x: X.hub, y: hy, label: '*' + s.id + '*\n' + clip(s.products[0] || s.title, 34),
      color: { background: hl ? COLORS.primary : COLORS.primaryTint, border: hl ? COLORS.primaryDark : COLORS.primary,
               highlight: { background: hl ? COLORS.primary : COLORS.primaryTint, border: COLORS.primaryDark } },
      font: { face: FACE, multi: 'md', size: 14, color: hl ? '#fff' : COLORS.primaryDark,
              bold: { size: 18, color: hl ? '#fff' : COLORS.primaryDark, face: FACE } },
      widthConstraint: { minimum: 230, maximum: 250 }, margin: 16, borderWidth: 3,
      title: s.id + '\n' + s.title + '\n' + s.summary,
    }));
    meta[hubId] = { type: 'hub', std: s, w: SIZE.hub[0], h: SIZE.hub[1] };

    let cursor = y;
    slots.forEach((sl, i) => {
      const cy = cursor + heights[i] / 2;
      cursor += heights[i];

      if (sl.type === 'product') {
        const pid = 'PR:' + s.id;
        nodes.push(nodeBase({
          id: pid, x: X.cat, y: cy, label: '*' + (s.product_label || 'Applies to') + '*\n' + clip(sl.name, 30),
          color: { background: '#fff', border: COLORS.primary },
          font: { face: FACE, multi: 'md', size: 13, color: COLORS.primaryDark, bold: { size: 12, color: COLORS.secondary, face: FACE } },
          widthConstraint: { minimum: 200, maximum: 230 },
        }));
        meta[pid] = { type: 'product', std: s, name: sl.name, w: SIZE.product[0], h: SIZE.product[1] };
        edges.push({ from: hubId, to: pid, label: s.product_rel || 'applies to', kind: 'rel' });
        return;
      }

      const c = sl.c, st = catStyle(c.kind);
      const cid = 'C:' + s.id + '|' + c.key;
      nodes.push(nodeBase({
        id: cid, x: X.cat, y: cy,
        label: '*' + c.label + '*  ' + (sl.open ? '▾' : '▸') + '\n' + c.items.length + ' ' + (NOUNS[c.kind] || 'items'),
        color: { background: st.bg, border: st.border, highlight: { background: st.bg, border: st.border } },
        font: { face: FACE, multi: 'md', size: 12, color: st.text, bold: { size: 15, color: st.text, face: FACE } },
        widthConstraint: { minimum: 190, maximum: 210 }, borderWidth: 2,
        title: 'Click to ' + (sl.open ? 'collapse' : 'expand') + ' ' + c.label.toLowerCase(),
      }));
      meta[cid] = { type: 'cat', std: s, cat: c, open: sl.open, key: s.id + '|' + c.key, w: SIZE.cat[0], h: SIZE.cat[1] };
      edges.push({ from: hubId, to: cid, label: c.relation, kind: 'rel' });

      if (sl.open) {
        const n = c.items.length;
        c.items.forEach((it, j) => {
          const lid = 'L:' + s.id + '|' + c.key + '|' + j;
          const ly = cy + (j - (n - 1) / 2) * LEAF_STEP;
          const second = c.kind === 'requirement' ? clip(it.value, 42) : clip(it.value, 36);
          nodes.push(nodeBase({
            id: lid, x: X.leaf, y: ly, label: '*' + clip(it.label, 30) + '*\n' + second,
            color: { background: '#fff', border: st.border, highlight: { background: '#fff', border: st.border } },
            font: { face: FACE, multi: 'md', size: 12, color: st.text, bold: { size: 13, color: COLORS.ink, face: FACE } },
            widthConstraint: { minimum: 210, maximum: 250 }, borderWidth: 1.5, margin: 9,
            shadow: { enabled: false },
            title: it.label + '\n' + it.value,
          }));
          meta[lid] = { type: 'leaf', std: s, cat: c, item: it, w: SIZE.leaf[0], h: SIZE.leaf[1] };
          edges.push({ from: cid, to: lid, kind: 'leaf' });
        });
      }
    });
    y += total + GAP;
  }

  // dashed links between hubs that share test methods / references / orders. Hubs are stacked in one
  // column, so a link that skips a hub is drawn as an arc out to the left instead of through it.
  const order = model.standards.map((s) => s.id);
  for (const l of model.links || []) {
    const gap = Math.abs(order.indexOf(l.a) - order.indexOf(l.b));
    const parts: string[] = [];
    if (l.tests.length) parts.push(l.tests.length + ' shared test method' + (l.tests.length > 1 ? 's' : ''));
    if (l.refs.length) parts.push(l.refs.length + ' shared reference' + (l.refs.length > 1 ? 's' : '') + ' / order');
    const [from, to] = order.indexOf(l.a) < order.indexOf(l.b) ? [l.a, l.b] : [l.b, l.a];
    edges.push({ from: 'S:' + from, to: 'S:' + to, label: gap === 1 ? parts.join(' · ') : '', title: parts.join(' · '),
                 kind: 'link', link: l, arc: gap > 1 });
  }

  const styled: VisEdge[] = edges.map((e, i) => {
    const font = { face: FACE, size: 12, color: COLORS.secondary, strokeWidth: 7, strokeColor: COLORS.neutral, align: 'middle' };
    const base: VisEdge = { id: 'e' + i, from: e.from, to: e.to, kind: e.kind, link: e.link, label: e.label, title: e.title,
      arrows: e.kind === 'link' ? { to: { enabled: false } } : { to: { enabled: true, scaleFactor: 0.55 } }, font };
    if (e.kind === 'rel') {
      return { ...base, width: 2, color: { color: COLORS.secondaryLine, highlight: COLORS.primary },
        smooth: { type: 'cubicBezier', forceDirection: 'horizontal', roundness: 0.55 } };
    }
    if (e.kind === 'leaf') {
      return { ...base, width: 1.5, color: { color: '#CBD5E1', highlight: COLORS.primary },
        smooth: { type: 'cubicBezier', forceDirection: 'horizontal', roundness: 0.5 } };
    }
    return { ...base, width: 2.5, dashes: [8, 8], color: { color: COLORS.primary, highlight: COLORS.primary },
      smooth: e.arc ? { type: 'curvedCCW', roundness: 0.5 } : false,   // bends left, away from the groups
      font: { ...font, color: COLORS.primary, vadjust: 0 } };
  });

  return { nodes, edges: styled, meta, hubY, stats: { standards: model.standards.length, nodes: nodes.length, edges: styled.length } };
}
