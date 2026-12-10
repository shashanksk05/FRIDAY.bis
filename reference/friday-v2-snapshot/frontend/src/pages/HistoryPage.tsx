import { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { Icon } from '../components/Icon';
import type { Conversation, ConversationSummary } from '../types';

const when = (t: number) => new Date(t * 1000).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

export function HistoryPage({ active, clientId, currentId, onOpen, onDeletedCurrent }: {
  active: boolean; clientId: string; currentId: string;
  onOpen: (c: Conversation) => void; onDeletedCurrent: () => void;
}) {
  const [list, setList] = useState<ConversationSummary[]>([]);
  const [error, setError] = useState('');

  const refresh = useCallback(() => {
    api.conversations(clientId).then((l) => { setList(l); setError(''); }).catch((e) => setError((e as Error).message));
  }, [clientId]);
  useEffect(() => { if (active) refresh(); }, [active, refresh]);

  const open = (id: string) => api.conversation(clientId, id).then(onOpen).catch((e) => setError((e as Error).message));
  const remove = async (c: ConversationSummary) => {
    if (!confirm(`Delete the conversation "${c.title}"?`)) return;
    try {
      await api.deleteConversation(clientId, c.id);
      if (c.id === currentId) onDeletedCurrent();
      refresh();
    } catch (e) { setError((e as Error).message); }
  };

  return (
    <section className={'view' + (active ? ' active' : '')} id="v-history">
      <div className="set-wrap">
        <h2>History</h2>
        <p className="lead">Your past conversations on this browser. Open one to see its answers and knowledge graph
          again, or carry on where you left off.</p>
        {error && <div className="note">{error}</div>}
        <div className="card set">
          {!list.length ? <p style={{ margin: 0 }}>No saved conversations yet. Ask a question on the Analyze page.</p> : (
            <div className="doclist">
              {list.map((c) => (
                <div key={c.id} className={'docrow' + (c.id === currentId ? ' current' : '')}>
                  <span className="ico sm"><Icon name="clock" size={17} /></span>
                  <button className="docmeta linkish" onClick={() => open(c.id)}>
                    <b>{c.title || 'Untitled'}</b>
                    <small>{c.messages} question{c.messages === 1 ? '' : 's'} · {when(c.updated_at)}{c.id === currentId ? ' · open now' : ''}</small>
                  </button>
                  <button className="iconbtn" aria-label={`Delete ${c.title}`} title="Delete" onClick={() => remove(c)}><Icon name="trash" size={17} /></button>
                </div>
              ))}
            </div>
          )}
        </div>
        <p className="fine">Saved on the FRIDAY server (MongoDB if configured, otherwise files), under a random id kept
          in this browser. There is no login: clearing this browser's data loses access to the list.</p>
      </div>
    </section>
  );
}
