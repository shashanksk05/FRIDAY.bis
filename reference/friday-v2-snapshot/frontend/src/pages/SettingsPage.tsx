import { useState } from 'react';
import { api } from '../api';
import type { Health, LlmStatus } from '../types';

const KEY_STATE: Record<string, string> = {
  ok: 'Valid', missing: 'Not set', invalid_key: 'Rejected', model_not_found: 'Model not found',
  quota: 'Quota reached', unavailable: 'Gemini unreachable', timeout: 'Timed out', unchecked: 'Not checked',
};

export function SettingsPage({ active, k, setK, auto, setAuto, health, healthError, onHealth, onClear }: {
  active: boolean; k: number; setK: (v: number) => void; auto: boolean; setAuto: (v: boolean) => void;
  health: Health | null; healthError: boolean; onHealth: (h: Health) => void; onClear: () => void;
}) {
  const [checking, setChecking] = useState(false);
  const [checkError, setCheckError] = useState('');

  const recheck = async () => {
    setChecking(true); setCheckError('');
    try {
      const r = await api.recheckKey();
      if (health) onHealth({ ...health, llm: r.llm, llm_status: r.llm_status });
    } catch { setCheckError('Could not reach the backend.'); }
    setChecking(false);
  };

  const st: LlmStatus | null | undefined = health?.llm_status;
  const sv = health?.services || {};
  return (
    <section className={'view' + (active ? ' active' : '')} id="v-settings">
      <div className="set-wrap">
        <h2>Settings</h2>
        <div className="card set"><h3>Retrieval depth</h3><p>How many clauses FRIDAY retrieves from the vector index for each question.</p>
          <div className="row"><input type="range" min={2} max={8} step={1} value={k} onChange={(e) => setK(+e.target.value)} /><b>{k}</b></div></div>
        <div className="card set"><h3>Auto-expand relevant groups</h3><p>Open the groups in the knowledge graph that match your question (for example, strength for a strength question).</p>
          <label className="switch"><input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /><span /></label></div>
        <div className="card set"><h3>Connection</h3><p>Where answers and graphs are coming from.</p>
          <div className="kv">
            <b>Database</b><span id="c1">{healthError ? 'Backend offline' : health?.backend || '-'}</span>
            <b>Details</b><span>{health?.note || (healthError ? '-' : 'OK')}</span>
            <b>LLM</b><span>{health ? health.llm || 'Off (showing closest clauses)' : '-'}</span>
            <b>API key</b><span style={{ color: st?.state === 'ok' ? 'var(--tertiary)' : '#92400E' }}>
              {checkError || (st ? `${KEY_STATE[st.state] || st.state}: ${st.message}` : '-')}</span>
            <b>Documents</b><span>{sv.documents || '-'}</span>
            <b>History</b><span title={sv.mongodb}>{sv.history || '-'}</span>
            <b>Answer cache</b><span title={sv.redis}>{sv.cache || '-'}</span>
          </div>
          <button className="btn ghost" style={{ marginTop: 14, padding: '10px 20px' }} onClick={recheck} disabled={checking}>
            {checking ? 'Checking...' : 'Re-check API key'}</button></div>
        <div className="card set"><h3>Conversation</h3><p>Start a new conversation. The current one stays in History.</p>
          <button className="btn ghost" onClick={onClear}>New conversation</button></div>
        <div className="card set"><h3>About the data</h3><p style={{ margin: 0 }}>Official records summarised from BIS and
          government publications, plus any PDFs added on the Documents page (marked as not verified). Verify limits against
          the official BIS text before relying on them.</p></div>
      </div>
    </section>
  );
}
