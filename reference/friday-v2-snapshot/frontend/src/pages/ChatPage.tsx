import { useEffect, useRef, useState, type FormEvent } from 'react';
import type { Last } from '../App';
import { Badge, BadgeRow } from '../components/Badge';
import { Icon } from '../components/Icon';
import { Markdown } from '../lib/markdown';
import { go } from '../lib/router';
import type { ChatResponse } from '../types';

export interface Message {
  id: string;
  role: 'user' | 'bot';
  text?: string;
  data?: ChatResponse;
  secs?: string;
  error?: string;
  pending?: boolean;
}

function Sidebar({ last }: { last: Last | null }) {
  // Only standards used by the latest answer are listed; the full dataset is never shown.
  const list = last ? last.data.graph.standards : [];
  return (
    <aside>
      <h2>Referenced Standards</h2>
      <div className="sub">
        {list.length ? `${list.length} standard${list.length === 1 ? '' : 's'} used in the latest answer` : 'Standards appear here as you ask'}
      </div>
      <div id="kb">
        {list.map((s) => (
          <button key={s.id} className="kb-item hit" onClick={() => go('graph')}>
            <span className="ico sm"><Icon name="file" size={17} /></span>
            <span><b>{s.id}</b>{s.badge ? <Badge badge={s.badge} small /> : <small>REGULATION</small>}</span>
            <span className="tick"><Icon name="check" size={13} /></span>
          </button>
        ))}
      </div>
    </aside>
  );
}

function Answer({ m }: { m: Message }) {
  const [open, setOpen] = useState(false);
  if (m.pending) return <div className="typing"><span /><span /><span /></div>;
  if (m.error) return <div className="bbody">Something went wrong talking to the backend ({m.error}). Please try again.</div>;
  const d = m.data!;
  if (d.blocked_by) return <div className="bbody"><p>{d.answer}</p></div>;
  const n = d.graph.standards.length;
  const toggle = () => setOpen((o) => !o);
  const usedUpload = d.sources.some((s) => s.uploaded);
  return (
    <>
      <div className="bhead">
        <span className="chip green">Answer</span>
        {usedUpload && <span className="chip violet">Uses an uploaded PDF</span>}
        <small>
          {m.secs ? `Answered in ${m.secs}s` : 'From history'}{d.cached ? ' (cached)' : ''}
          {n ? ` · ${n} standard${n === 1 ? '' : 's'}` : ''}
        </small>
      </div>
      <div className="bbody"><Markdown text={d.answer} onCite={toggle} /></div>
      {d.note && <div className="note">{d.note}</div>}
      <BadgeRow standards={d.graph.standards} />
      {d.disclaimer && <div className="disclaimer">{d.disclaimer}</div>}
      <div className={'srcs' + (open ? ' open' : '')}>
        {d.sources.map((s) => (
          <div key={s.n} className={'src' + (s.uploaded ? ' uploaded' : '')}>
            <b>[{s.n}] {s.standard_id} › {s.section}</b>
            {s.uploaded && <span className="tag">Uploaded – not verified</span>}<br />{s.text}
          </div>
        ))}
      </div>
      <div className="bfoot">
        {n > 0 && <button className="link" onClick={() => go('graph')}><Icon name="graph" size={15} />View knowledge graph</button>}
        {d.sources.length > 0 && <button className="link" onClick={toggle}><Icon name="doc" size={15} />Sources ({d.sources.length})</button>}
      </div>
    </>
  );
}

export function ChatPage({ active, messages, last, busy, onAsk }:
  { active: boolean; messages: Message[]; last: Last | null; busy: boolean; onAsk: (q: string) => void }) {
  const [q, setQ] = useState('');
  const chatRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => { if (active) setTimeout(() => inputRef.current?.focus(), 50); }, [active]);
  useEffect(() => { const el = chatRef.current; if (el) el.scrollTop = el.scrollHeight; }, [messages]);
  useEffect(() => { if (!busy && active) inputRef.current?.focus(); }, [busy, active]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const v = q.trim();
    if (!v || busy) return;
    setQ('');
    onAsk(v);
  };

  return (
    <section className={'view' + (active ? ' active' : '')} id="v-chat">
      <div className="chat-wrap">
        <Sidebar last={last} />
        <div className="card chat-card">
          <div id="chat" ref={chatRef}>
            {!messages.length && (
              <div className="greet">
                <div className="ico" style={{ margin: '0 auto' }}><Icon name="spark" size={22} /></div>
                <h3>Hi, I'm FRIDAY.</h3>
                <p>Ask anything about BIS standards: requirements, test methods and certification. I answer from the
                  indexed standards and show you how they connect.</p>
              </div>
            )}
            {messages.map((m) => m.role === 'user'
              ? <div key={m.id} className="u">{m.text}</div>
              : <div key={m.id} className="b"><div className="ico"><Icon name="spark" size={17} /></div><div className="bcard"><Answer m={m} /></div></div>)}
          </div>
          <div className="composer">
            <form id="form" onSubmit={submit}>
              <input id="q" ref={inputRef} autoComplete="off" placeholder="Ask about a BIS standard..." value={q}
                     onChange={(e) => setQ(e.target.value)} />
              <button className="send" id="send" aria-label="Send" disabled={busy}><Icon name="send" size={20} /></button>
            </form>
          </div>
        </div>
      </div>
    </section>
  );
}
