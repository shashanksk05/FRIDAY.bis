// Reads a graph model (JSON on stdin), lays it out collapsed and fully expanded,
// and fails if any two nodes overlap or any edge points at a missing node.
import * as GL from '../frontend/src/lib/graphLayout.ts';
const kw = (q) => [...GL.relevantKeys(q)].sort().join(',');
const expectKw = [['Compare IS 269 and IS 1489', ''], ['compressive strength of 53 grade', 'mechanical,strength'],
                  ['What tests are needed for OPC certification?', 'scheme,tests'], ['Is it legal to sell cement without the ISI mark?', 'law,marking,qco,scheme'], ['Which cement near the sea?', 'chemical']];
let kwFail = 0;
expectKw.forEach(([q, want]) => { if (kw(q) !== want) { console.error(`relevantKeys("${q}") = "${kw(q)}", wanted "${want}"`); kwFail++; } });
if (kwFail) process.exit(1);
let raw = '';
process.stdin.on('data', (d) => (raw += d));
process.stdin.on('end', () => {
  const model = JSON.parse(raw);
  const states = {
    collapsed: new Map(),
    'auto (query: strength)': null,
    'expand all': new Map(model.standards.flatMap((s) => s.categories.map((c) => [s.id + '|' + c.key, true]))),
  };
  let failures = 0;
  for (const [name, overrides] of Object.entries(states)) {
    const g = GL.layout(model, { query: 'compressive strength of 53 grade', autoExpand: overrides === null, overrides: overrides || new Map() });
    const ids = new Set(g.nodes.map((n) => n.id));
    g.edges.forEach((e) => { if (!ids.has(e.from) || !ids.has(e.to)) { console.error('dangling edge', e); failures++; } });
    const box = (n) => { const m = g.meta[n.id]; return { l: n.x - m.w / 2, r: n.x + m.w / 2, t: n.y - m.h / 2, b: n.y + m.h / 2 }; };
    for (let i = 0; i < g.nodes.length; i++) {
      for (let j = i + 1; j < g.nodes.length; j++) {
        const a = box(g.nodes[i]), b = box(g.nodes[j]), pad = 8;
        if (a.l < b.r + pad && b.l < a.r + pad && a.t < b.b + pad && b.t < a.b + pad) {
          console.error(`[${name}] overlap: ${g.nodes[i].id} <> ${g.nodes[j].id}`); failures++;
        }
      }
    }
    console.log(`${name}: ${g.stats.nodes} nodes, ${g.stats.edges} edges, standards=${g.stats.standards}`);
  }
  process.exit(failures ? 1 : 0);
});
