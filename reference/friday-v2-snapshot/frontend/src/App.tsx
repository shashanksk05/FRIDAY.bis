import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api';
import { Icon } from './components/Icon';
import { go, viewFromHash, type View } from './lib/router';
import { load, newId, save, clientId } from './lib/storage';
import { ChatPage, type Message } from './pages/ChatPage';
import { DocumentsPage } from './pages/DocumentsPage';
import { GraphPage } from './pages/GraphPage';
import { HistoryPage } from './pages/HistoryPage';
import { HomePage } from './pages/HomePage';
import { SettingsPage } from './pages/SettingsPage';
import type { ChatResponse, Conversation, Health, Turn } from './types';

const NAV: [View, string][] = [['chat', 'Analyze'], ['graph', 'Knowledge Graph'], ['documents', 'Documents'],
                               ['history', 'History'], ['settings', 'Settings']];

/** The answer the knowledge graph, charts and sources currently show. */
export interface Last {
  query: string;
  focus: string;   // the stand-alone search query: follow-ups like "and for 43 grade?" expand the right groups
  data: ChatResponse;
}


export default function App() {
  const [view, setView] = useState<View>(viewFromHash);
  const [messages, setMessages] = useState<Message[]>([]);
  const [last, setLast] = useState<Last | null>(null);
  const [busy, setBusy] = useState(false);
  const [graphDot, setGraphDot] = useState(false);
  const [k, setK] = useState<number>(() => load('k', 4));
  const [auto, setAuto] = useState<boolean>(() => load('auto', true));
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState(false);
  const history = useRef<Turn[]>([]);
  const convId = useRef<string>(newId());
  const client = useRef<string>(clientId());

  useEffect(() => {
    const onHash = () => { setView(viewFromHash()); window.scrollTo(0, 0); };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);
  useEffect(() => { if (view === 'graph') setGraphDot(false); }, [view]);
  useEffect(() => { save('k', k); }, [k]);
  useEffect(() => { save('auto', auto); }, [auto]);
  const refreshHealth = useCallback(() => {
    api.health().then((h) => { setHealth(h); setHealthError(false); }).catch(() => setHealthError(true));
  }, []);
  useEffect(refreshHealth, [refreshHealth]);

  const ask = useCallback(async (text: string) => {
    if (busy) return;
    setBusy(true);
    if (viewFromHash() !== 'chat') go('chat');
    const pendingId = newId();
    setMessages((m) => [...m, { id: newId(), role: 'user', text }, { id: pendingId, role: 'bot', pending: true }]);
    const t0 = performance.now();
    let reply: Message;
    try {
      const d = await api.chat({ message: text, history: history.current, k, client_id: client.current,
                                 conversation_id: convId.current });
      const secs = ((performance.now() - t0) / 1000).toFixed(1);
      reply = { id: pendingId, role: 'bot', data: d, secs };
      if (!d.blocked_by) {   // a guardrail reply is not part of the conversation; the last graph stays as it was
        history.current = [...history.current, { role: 'user' as const, content: text },
                           { role: 'assistant' as const, content: d.answer }].slice(-8);
        setLast({ query: text, focus: d.query_used || text, data: d });
        if (d.graph.standards.length) setGraphDot(true);
      }
    } catch (err) {
      reply = { id: pendingId, role: 'bot', error: (err as Error).message };
    }
    setMessages((m) => m.map((x) => (x.id === pendingId ? reply : x)));
    setBusy(false);
  }, [busy, k]);

  const newChat = useCallback(() => {
    history.current = [];
    convId.current = newId();
    setMessages([]);
    setLast(null);
    setGraphDot(false);
    go('chat');
  }, []);

  const openConversation = useCallback((c: Conversation) => {
    convId.current = c.id;
    const msgs: Message[] = [];
    const turns: Turn[] = [];
    let lastGood: Last | null = null;
    for (const m of c.messages) {
      msgs.push({ id: newId(), role: 'user', text: m.question }, { id: newId(), role: 'bot', data: m.response });
      if (!m.response.blocked_by) {
        turns.push({ role: 'user', content: m.question }, { role: 'assistant', content: m.response.answer });
        lastGood = { query: m.question, focus: m.response.query_used || m.question, data: m.response };
      }
    }
    history.current = turns.slice(-8);
    setMessages(msgs);
    setLast(lastGood);
    go('chat');
  }, []);

  return (
    <>
      <header>
        <button className="brand" onClick={() => go('home')}>FRIDAY – BIS Made Easy</button>
        <nav className="pill" id="nav">
          {NAV.map(([v, label]) => (
            <button key={v} className={view === v ? 'active' : ''} onClick={() => go(v)}>
              {label}{v === 'graph' && <span className={'dot' + (graphDot ? ' on' : '')} />}
            </button>
          ))}
        </nav>
        <div className="right">
          <button className="newchat" onClick={newChat} title="Start a new conversation"><Icon name="newchat" size={16} />New chat</button>
          <span className="avatar"><Icon name="user" size={18} /></span>
        </div>
      </header>

      <HomePage active={view === 'home'} onAsk={ask} />
      <ChatPage active={view === 'chat'} messages={messages} last={last} busy={busy} onAsk={ask} />
      <GraphPage active={view === 'graph'} last={last} auto={auto} />
      <DocumentsPage active={view === 'documents'} enabled={health ? health.uploads_enabled : true} />
      <HistoryPage active={view === 'history'} clientId={client.current} currentId={convId.current} onOpen={openConversation}
                   onDeletedCurrent={newChat} />
      <SettingsPage active={view === 'settings'} k={k} setK={setK} auto={auto} setAuto={setAuto} health={health}
                    healthError={healthError} onHealth={setHealth} onClear={newChat} />
    </>
  );
}
