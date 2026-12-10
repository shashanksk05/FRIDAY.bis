import { useCallback, useEffect, useRef, useState, type DragEvent } from 'react';
import { api } from '../api';
import { Icon } from '../components/Icon';
import type { UploadedDoc } from '../types';

const MAX_MB = 10;

export function DocumentsPage({ active, enabled }: { active: boolean; enabled: boolean }) {
  const [docs, setDocs] = useState<UploadedDoc[]>([]);
  const [title, setTitle] = useState('');
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const input = useRef<HTMLInputElement>(null);

  const refresh = useCallback(() => { api.documents().then((r) => setDocs(r.documents)).catch(() => {}); }, []);
  useEffect(() => { if (active) refresh(); }, [active, refresh]);

  const upload = async (file: File | undefined) => {
    if (!file || busy) return;
    if (!file.name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
      setMsg({ ok: false, text: 'Please choose a PDF file.' }); return;
    }
    if (file.size > MAX_MB * 1024 * 1024) { setMsg({ ok: false, text: `The file is larger than ${MAX_MB} MB.` }); return; }
    setBusy(true); setMsg(null);
    try {
      const d = await api.upload(file, title.trim());
      const red = d.redacted.length ? ` Personal data removed: ${d.redacted.join(', ')}.` : '';
      setMsg({ ok: true, text: `Added "${d.title}" (${d.pages} page${d.pages === 1 ? '' : 's'}, ${d.chunks} searchable passages).${red} You can ask about it now.` });
      setTitle('');
      refresh();
    } catch (e) {
      setMsg({ ok: false, text: (e as Error).message });
    }
    setBusy(false);
    if (input.current) input.current.value = '';
  };

  const remove = async (d: UploadedDoc) => {
    if (!confirm(`Delete "${d.title}"? FRIDAY will stop using it in answers.`)) return;
    try { await api.deleteDocument(d.key); refresh(); }
    catch (e) { setMsg({ ok: false, text: (e as Error).message }); }
  };

  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files[0]); };

  return (
    <section className={'view' + (active ? ' active' : '')} id="v-documents">
      <div className="set-wrap">
        <h2>Documents</h2>
        <p className="lead">Add your own PDF (a supplier's test certificate, a draft standard, a circular) and FRIDAY will
          search it alongside the official records. Uploaded documents are marked <span className="badge uploaded">Uploaded – not verified</span> wherever they are used.</p>
        {!enabled ? (
          <div className="card set"><h3>Uploads are switched off</h3><p>This server was started with UPLOADS_ENABLED=false.</p></div>
        ) : (
          <div className="card set">
            <h3>Upload a PDF</h3>
            <p>Text PDFs only (scanned images can't be read), up to {MAX_MB} MB and 150 pages. It must be about BIS or
              Indian Standards. Phone numbers, email addresses, PAN, GSTIN and Aadhaar numbers are removed before the
              text is stored, and the PDF file itself is not kept.</p>
            <input className="text" placeholder="Title (optional - taken from the first page if empty)" maxLength={120}
                   value={title} onChange={(e) => setTitle(e.target.value)} disabled={busy} />
            <div className={'drop' + (drag ? ' over' : '') + (busy ? ' busy' : '')}
                 onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
                 onClick={() => !busy && input.current?.click()} role="button" tabIndex={0}
                 onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') input.current?.click(); }}>
              <span className="ico"><Icon name="upload" /></span>
              <b>{busy ? 'Reading and indexing...' : 'Drop a PDF here or click to choose'}</b>
              <small>It becomes searchable as soon as it is added</small>
              <input ref={input} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => upload(e.target.files?.[0])} />
            </div>
            {msg && <div className={msg.ok ? 'okmsg' : 'note'}>{msg.text}</div>}
          </div>
        )}
        <div className="card set">
          <h3>Uploaded documents ({docs.length})</h3>
          {!docs.length ? <p style={{ margin: 0 }}>Nothing uploaded yet.</p> : (
            <div className="doclist">
              {docs.map((d) => (
                <div key={d.key} className="docrow">
                  <span className="ico sm"><Icon name="file" size={17} /></span>
                  <div className="docmeta">
                    <b>{d.title}</b>
                    <small>{d.filename} · {d.pages} page{d.pages === 1 ? '' : 's'} · added {d.uploaded_at}
                      {d.detected_number ? ` · mentions ${d.detected_number}` : ''}</small>
                    {d.links.length > 0 && <small>Linked to: {d.links.join(', ')}</small>}
                  </div>
                  <button className="iconbtn" aria-label={`Delete ${d.title}`} title="Delete" onClick={() => remove(d)}><Icon name="trash" size={17} /></button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
