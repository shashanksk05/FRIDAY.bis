// The small markdown subset FRIDAY's answers use, rendered to React elements (never raw HTML),
// with [1] / [1, 2] citations turned into buttons.
import type { ReactNode } from 'react';

function inline(text: string, onCite: () => void, key: string): ReactNode[] {
  const out: ReactNode[] = [];
  const re = /\*\*(.+?)\*\*|\[(\d+(?:\s*,\s*\d+)*)\]/g;
  let last = 0, m: RegExpExecArray | null, i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    if (m[1] !== undefined) out.push(<b key={`${key}b${i++}`}>{m[1]}</b>);
    else m[2].split(',').forEach((n) => out.push(
      <button key={`${key}c${i++}`} className="cite" onClick={onCite}>{n.trim()}</button>));
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

export function Markdown({ text, onCite }: { text: string; onCite: () => void }) {
  const blocks: ReactNode[] = [];
  let list: { type: 'ul' | 'ol'; items: ReactNode[] } | null = null;
  const close = () => {
    if (!list) return;
    const k = 'l' + blocks.length;
    blocks.push(list.type === 'ul' ? <ul key={k}>{list.items}</ul> : <ol key={k}>{list.items}</ol>);
    list = null;
  };
  String(text).split('\n').forEach((raw, idx) => {
    const line = raw.trim();
    const k = String(idx);
    let m: RegExpMatchArray | null;
    if (!line) return close();
    if ((m = line.match(/^[-*•] (.+)$/)) || (m = line.match(/^\d+[.)] (.+)$/))) {
      const type = /^\d/.test(line) ? 'ol' : 'ul';
      if (!list || list.type !== type) { close(); list = { type, items: [] }; }
      list.items.push(<li key={k}>{inline(m[1], onCite, k)}</li>);
      return;
    }
    close();
    if ((m = line.match(/^\*\*([^*]+?)\*\*:?$/))) { blocks.push(<div key={k} className="sec">{m[1]}</div>); return; }
    if (/^\*\*(In short|Short answer):?\*\*/i.test(line)) { blocks.push(<div key={k} className="sa">{inline(line, onCite, k)}</div>); return; }
    blocks.push(<p key={k}>{inline(line, onCite, k)}</p>);
  });
  close();
  return <>{blocks}</>;
}
