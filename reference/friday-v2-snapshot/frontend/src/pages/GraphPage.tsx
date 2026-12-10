import { useCallback, useEffect, useRef, useState } from 'react';
import { DataSet } from 'vis-data/peer';
import { Network } from 'vis-network/peer';
import 'vis-network/styles/vis-network.css';
import type { Last } from '../App';
import { Badge } from '../components/Badge';
import { ChartsPane } from '../components/ChartsPane';
import { Icon } from '../components/Icon';
import { layout, type Layout, type NodeMeta, type VisEdge, type VisNode } from '../lib/graphLayout';
import { go } from '../lib/router';
import type { Category, GraphModel, GraphStandard, Source } from '../types';

type Pane = 'graph' | 'charts' | 'sources';
type Detail = NodeMeta | { type: 'catDetail'; std: GraphStandard; cat: Category } | null;

const EMPTY_MSG = 'Ask a question and FRIDAY maps the standards behind the answer: what they specify, how they are tested and how they relate.';

function DetailPanel({ d, model }: { d: Detail; model: GraphModel | null }) {
  if (!d || !model) return <div className="hint">Click a group to expand it. Click any node to see its details here. Drag to move, scroll to zoom.</div>;
  if (d.type === 'hub') {
    const s = d.std;
    const links = (model.links || []).filter((l) => l.a === s.id || l.b === s.id);
    const n = (k: string) => (s.categories.find((c) => c.key === k) || { items: [] }).items.length;
    const req = s.categories.filter((c) => c.kind === 'requirement').reduce((a, c) => a + c.items.length, 0);
    return (
      <>
        <h4>{s.id}</h4><div>{s.title}</div>
        {s.badge && <><div style={{ marginTop: 8 }}><Badge badge={s.badge} /></div>
          <div style={{ marginTop: 4, color: 'var(--muted)' }}>{s.badge.detail}</div></>}
        <div style={{ marginTop: 6 }}>{s.summary}</div>
        <table><tbody>
          <tr><td>{s.kind === 'regulation' ? 'Key facts' : 'Requirements'}</td><td>{req}</td></tr>
          <tr><td>Test methods</td><td>{n('tests')}</td></tr>
          <tr><td>Linked standards</td><td>{n('refs') + n('covers')}</td></tr>
          <tr><td>Legal links</td><td>{n('qco') + n('scheme') + n('law') + n('issued')}</td></tr>
        </tbody></table>
        {links.map((l) => (
          <div key={l.a + l.b} style={{ marginTop: 8 }}>
            Shares {l.tests.length} test method{l.tests.length === 1 ? '' : 's'} with <b>{l.a === s.id ? l.b : l.a}</b>
          </div>
        ))}
      </>
    );
  }
  if (d.type === 'cat' || d.type === 'catDetail') {
    const c = d.cat;
    return (
      <>
        <h4>{c.label}</h4><div>{d.std.id} <b>{c.relation}</b> these {c.items.length} items.</div>
        <table><tbody>{c.items.map((it, i) => <tr key={i}><td>{it.label}</td><td>{it.value}</td></tr>)}</tbody></table>
      </>
    );
  }
  if (d.type === 'leaf') {
    return <><h4>{d.item.label}</h4><div>{d.item.value}</div>
      <div style={{ marginTop: 8, color: 'var(--muted)' }}>{d.std.id} › {d.cat.label}</div></>;
  }
  return <><h4>{d.name}</h4><div>{d.std.kind === 'regulation' ? `${d.std.id} is a ${d.name}.` : `The product type covered by ${d.std.id}.`}</div></>;
}

function SourcesPane({ sources }: { sources: Source[] }) {
  return (
    <div className="srcgrid">
      {sources.map((s) => (
        <div key={s.n} className="srccard">
          <div className="h"><span className="n">{s.n}</span>{s.standard_id} › {s.section}
            {s.uploaded && <span className="tag">Uploaded – not verified</span>}
            <span className="bar" title={`relevance ${s.score}`}><i style={{ width: `${Math.max(6, Math.min(100, s.score * 100))}%` }} /></span>
          </div>
          <p>{s.text}</p>
        </div>
      ))}
    </div>
  );
}

export function GraphPage({ active, last, auto }: { active: boolean; last: Last | null; auto: boolean }) {
  const [pane, setPane] = useState<Pane>('graph');
  const [overrides, setOverrides] = useState<Map<string, boolean>>(new Map());
  const [detail, setDetail] = useState<Detail>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [drawError, setDrawError] = useState('');
  const [g, setG] = useState<Layout | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const net = useRef<Network | null>(null);
  const nodes = useRef<DataSet<VisNode> | null>(null);
  const edges = useRef<DataSet<VisEdge> | null>(null);
  const gRef = useRef<Layout | null>(null);
  const needsFit = useRef(false);
  const activeRef = useRef(active);
  activeRef.current = active;

  const model = last?.data.graph ?? null;
  const hasGraph = !!model && model.standards.length > 0;

  const visible = () => activeRef.current && !!box.current && box.current.offsetWidth > 0;

  const fit = useCallback(() => {
    const n = net.current, lay = gRef.current;
    if (!n || !lay) return;
    n.fit({ animation: false });
    if (n.getScale() < 0.6) {   // too small to read: zoom to a readable level on the top-left of the graph
      const first = lay.nodes[0];
      n.moveTo({ position: { x: first.x + 360, y: first.y + 120 }, scale: 0.75, animation: { duration: 350, easingFunction: 'easeInOutQuad' } });
    }
  }, []);

  // A new answer: reset expanded groups and selection, and fit once the page is visible.
  useEffect(() => { setOverrides(new Map()); setDetail(null); needsFit.current = true; setDrawError(''); }, [last]);
  // Changing the auto-expand setting re-applies it from scratch.
  useEffect(() => { setOverrides(new Map()); needsFit.current = true; }, [auto]);

  // (Re)draw whenever the answer, the expanded groups or the auto setting change.
  useEffect(() => {
    if (!hasGraph || !box.current) {
      net.current?.destroy(); net.current = null; gRef.current = null; setG(null);
      return;
    }
    try {
      const lay = layout(model!, { query: last!.focus, autoExpand: auto, overrides });
      gRef.current = lay; setG(lay);
      if (!net.current) {
        nodes.current = new DataSet<VisNode>(lay.nodes);
        edges.current = new DataSet<VisEdge>(lay.edges);
        net.current = new Network(box.current, { nodes: nodes.current, edges: edges.current } as never, {
          physics: false, layout: { improvedLayout: false },
          interaction: { hover: true, tooltipDelay: 150, zoomView: true, dragView: true, selectConnectedEdges: true },
          nodes: { chosen: true }, edges: { chosen: { edge: (v: { width: number }) => { v.width = 3.5; } } as never },
        });
        document.fonts?.ready.then(() => net.current?.redraw());
      } else {
        nodes.current!.clear(); edges.current!.clear();
        nodes.current!.add(lay.nodes); edges.current!.add(lay.edges);
      }
      // The graph is often rebuilt while another page is showing (zero size), so fitting waits until visible.
      if (needsFit.current && visible()) { needsFit.current = false; setTimeout(fit, 30); }
    } catch (e) {
      console.error(e);
      setDrawError('The knowledge graph could not be drawn. The answer is unaffected; reload the page to try again.');
    }
  }, [model, last, auto, overrides, hasGraph, fit]);

  // Click handling reads the current layout through a ref, so the handler is attached once.
  useEffect(() => {
    const n = net.current;
    if (!n) return;
    const onClick = (p: { nodes: string[] }) => {
      const id = p.nodes[0];
      const lay = gRef.current;
      if (!id || !lay) { setDetail(null); return; }
      const m = lay.meta[id];
      if (!m) return;
      if (m.type === 'cat') {
        setOverrides((o) => new Map(o).set(m.key, !m.open));
        setTimeout(() => net.current?.focus('C:' + m.key, { scale: Math.max(net.current.getScale(), 0.7), animation: { duration: 400, easingFunction: 'easeInOutQuad' } }), 30);
        setDetail({ type: 'catDetail', std: m.std, cat: m.cat });
      } else setDetail(m);
    };
    n.on('click', onClick as never);
    return () => { n.off('click', onClick as never); };
  }, [g === null]); // eslint-disable-line react-hooks/exhaustive-deps

  // Showing the page (or switching back to the Graph tab) resizes and, if needed, fits.
  useEffect(() => {
    if (!active || pane !== 'graph') return;
    const t = setTimeout(() => {
      if (!net.current || !visible()) return;
      net.current.setSize('100%', '100%'); net.current.redraw();
      if (needsFit.current) { needsFit.current = false; fit(); }
    }, 30);
    return () => clearTimeout(t);
  }, [active, pane, fit]);

  const setAll = (open: boolean) => {
    if (!model) return;
    const m = new Map<string, boolean>();
    model.standards.forEach((s) => s.categories.forEach((c) => m.set(s.id + '|' + c.key, open)));
    needsFit.current = true;
    setOverrides(m);
  };
  const zoomBy = (f: number) => net.current?.moveTo({ scale: net.current.getScale() * f, animation: { duration: 200, easingFunction: 'easeInOutQuad' } });
  const exportPng = () => {
    const c = box.current?.querySelector('canvas');
    if (!c) return;
    const a = document.createElement('a');
    a.href = c.toDataURL('image/png'); a.download = 'friday-knowledge-graph.png'; a.click();
  };

  const showGraph = pane === 'graph';
  const vis = (on: boolean) => ({ visibility: on ? 'visible' as const : 'hidden' as const });
  const emptyMsg = drawError || (last && !hasGraph
    ? "This answer doesn't cite any standard, so there is nothing to map. Ask about a specific product or standard."
    : EMPTY_MSG);

  return (
    <section className={'view' + (active ? ' active' : '')} id="v-graph">
      <div className="g-shell">
        <div className="g-tabs">
          <div className="seg" id="gseg">
            {(['graph', 'charts', 'sources'] as Pane[]).map((p) => (
              <button key={p} className={pane === p ? 'active' : ''} onClick={() => setPane(p)}>{p[0].toUpperCase() + p.slice(1)}</button>
            ))}
          </div>
          {hasGraph && <div className="qpill">Showing: {last!.query}</div>}
        </div>
        <div className="g-main">
          <div id="network" ref={box} style={vis(showGraph)} />
          {(!hasGraph || drawError) && (
            <div className="g-empty" style={vis(showGraph)}>
              <div className="card" style={{ padding: '32px 38px', textAlign: 'center', maxWidth: 420 }}>
                <div className="ico" style={{ margin: '0 auto 14px' }}><Icon name="graph" /></div>
                <h3 style={{ margin: '0 0 8px' }}>No graph yet</h3>
                <p style={{ color: 'var(--muted)', lineHeight: 1.55, margin: '0 0 18px' }}>{emptyMsg}</p>
                <button className="btn primary" onClick={() => go('chat')}>Go to Analyze</button>
              </div>
            </div>
          )}
          <div className={'card insights' + (collapsed ? ' collapsed' : '')} id="insights" style={vis(showGraph)}>
            <div className="ins-head">
              <h3>Graph Insights</h3>
              <button className="ins-toggle" aria-label={collapsed ? 'Expand insights' : 'Collapse insights'} aria-expanded={!collapsed}
                      onClick={() => setCollapsed((c) => !c)}><Icon name="chevron" size={18} /></button>
            </div>
            <div className="ins-body">
              <div className="lg"><i style={{ background: 'var(--primary)', borderColor: 'var(--primary-dark)' }} /><div><b>Standard</b><small>Retrieved for your question</small></div></div>
              <div className="lg"><i style={{ background: 'var(--tertiary-tint)', borderColor: 'var(--tertiary)' }} /><div><b>Requirements</b><small>Measurable limits the standard specifies</small></div></div>
              <div className="lg"><i style={{ background: 'var(--secondary-tint)', borderColor: 'var(--secondary)' }} /><div><b>Test methods</b><small>How compliance is checked</small></div></div>
              <div className="lg"><i style={{ background: '#F1F5F9', borderColor: '#94A3B8' }} /><div><b>Related standards</b><small>Other IS documents it refers to</small></div></div>
              <div className="lg"><i className="dash" style={{ borderColor: 'var(--primary)' }} /><div><b>Shared link</b><small>Standards that use the same tests</small></div></div>
              <div className="detail" id="detail"><DetailPanel d={detail} model={model} /></div>
              <button className="export" onClick={exportPng}><Icon name="download" size={16} />EXPORT PNG</button>
            </div>
          </div>
          <div className="card zoom" style={vis(showGraph)}>
            <button onClick={() => zoomBy(1.25)} aria-label="Zoom in"><Icon name="plus" /></button>
            <button onClick={() => zoomBy(0.8)} aria-label="Zoom out"><Icon name="minus" /></button>
            <button onClick={fit} aria-label="Fit"><Icon name="fit" /></button>
          </div>
          {hasGraph && g && (
            <div className="card stats" style={vis(showGraph)}>
              <div className="q">{last!.query}</div>
              <div className="row">
                <div className="stat"><small>STANDARDS</small><b>{g.stats.standards}</b></div>
                <div className="stat"><small>NODES</small><b>{g.stats.nodes}</b></div>
                <div className="stat"><small>RELATIONS</small><b>{g.stats.edges}</b></div>
              </div>
              <div className="acts"><button onClick={() => setAll(true)}>Expand all</button><button onClick={() => setAll(false)}>Collapse all</button></div>
            </div>
          )}
        </div>
        <div className={'g-pane' + (pane === 'charts' ? ' active' : '')}>
          {last ? <ChartsPane charts={last.data.charts} /> : <div className="empty">Ask a question to see charts.</div>}
        </div>
        <div className={'g-pane' + (pane === 'sources' ? ' active' : '')}>
          {last ? <SourcesPane sources={last.data.sources} /> : <div className="empty">Ask a question to see its sources.</div>}
        </div>
      </div>
    </section>
  );
}
