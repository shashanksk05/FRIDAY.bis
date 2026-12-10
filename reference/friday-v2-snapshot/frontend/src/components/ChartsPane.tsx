import { useEffect, useRef, useState } from 'react';
import {
  BarController, BarElement, CategoryScale, Chart, Legend, LinearScale, LineController, LineElement, PointElement, Tooltip,
} from 'chart.js';
import type { Charts } from '../types';

Chart.register(LineController, LineElement, PointElement, BarController, BarElement, CategoryScale, LinearScale, Legend, Tooltip);

const PAL = ['#115E59', '#475569', '#166534', '#14B8A6', '#94A3B8', '#4ADE80'];
const font = { family: 'Manrope' };

function useChart(build: (canvas: HTMLCanvasElement) => Chart, deps: unknown[]) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    let chart: Chart | null = null;
    try { chart = build(ref.current); } catch (e) { console.error(e); }
    return () => chart?.destroy();
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  return ref;
}

function StrengthChart({ s }: { s: NonNullable<Charts['strength']> }) {
  const ref = useChart((c) => new Chart(c, {
    type: 'line',
    data: { labels: s.ages.map((a) => a + ' days'),
      datasets: s.series.map((x, i) => ({ label: x.name, data: x.data, borderColor: PAL[i % 6], backgroundColor: PAL[i % 6],
        borderWidth: 3, tension: 0.3, spanGaps: true, pointRadius: 4 })) },
    options: { responsive: true, plugins: { legend: { labels: { font } } }, scales: { y: { title: { display: true, text: 'MPa' } } } },
  }), [s]);
  return <div className="chartbox"><h4>Compressive strength development (MPa, minimum)</h4><canvas ref={ref} /></div>;
}

function CompareChart({ compare }: { compare: Charts['compare'] }) {
  const [i, setI] = useState(0);
  const m = compare[Math.min(i, compare.length - 1)];
  const ref = useChart((c) => new Chart(c, {
    type: 'bar',
    data: { labels: m.series.map((s) => s.name),
      datasets: [{ label: `${m.metric} (${m.unit})`, data: m.series.map((s) => s.value),
        backgroundColor: m.series.map((_, j) => PAL[j % 6]), borderRadius: 8 }] },
    options: { responsive: true, plugins: { legend: { display: false } } },
  }), [m]);
  return (
    <div className="chartbox">
      <h4>Compare <select value={i} onChange={(e) => setI(+e.target.value)}>
        {compare.map((x, j) => <option key={j} value={j}>{`${x.metric} (${x.kind} ${x.unit})`}</option>)}
      </select></h4>
      <canvas ref={ref} />
    </div>
  );
}

export function ChartsPane({ charts }: { charts: Charts }) {
  if (!charts.strength && !charts.compare.length) return <div className="empty">No numeric requirements to chart for this answer.</div>;
  return (
    <>
      {charts.strength && <StrengthChart s={charts.strength} />}
      {charts.compare.length > 0 && <CompareChart key={charts.compare.map((c) => c.metric).join('|')} compare={charts.compare} />}
    </>
  );
}
