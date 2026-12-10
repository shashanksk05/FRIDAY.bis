import type { ChatResponse, Conversation, ConversationSummary, Health, LlmStatus, Turn, UploadedDoc } from './types';

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body && typeof body.detail === 'string') msg = body.detail;
    } catch {
      /* not JSON */
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

const post = (url: string, body: unknown) =>
  fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

export const api = {
  health: () => fetch('/api/health').then((r) => json<Health>(r)),
  examples: () => fetch('/api/examples').then((r) => json<string[]>(r)),
  recheckKey: () =>
    fetch('/api/llm/check', { method: 'POST' }).then((r) => json<{ llm: string | false; llm_status: LlmStatus }>(r)),

  chat: (body: { message: string; history: Turn[]; k: number; client_id: string; conversation_id: string }) =>
    post('/api/chat', body).then((r) => json<ChatResponse>(r)),

  documents: () => fetch('/api/documents').then((r) => json<{ enabled: boolean; documents: UploadedDoc[] }>(r)),
  upload: (file: File, title: string) => {
    const form = new FormData();
    form.append('file', file);
    form.append('title', title);
    return fetch('/api/documents', { method: 'POST', body: form }).then((r) => json<UploadedDoc>(r));
  },
  deleteDocument: (key: string) =>
    fetch(`/api/documents/${encodeURIComponent(key)}`, { method: 'DELETE' }).then((r) => json<unknown>(r)),

  conversations: (clientId: string) =>
    fetch(`/api/conversations?client_id=${clientId}`).then((r) => json<ConversationSummary[]>(r)),
  conversation: (clientId: string, id: string) =>
    fetch(`/api/conversations/${id}?client_id=${clientId}`).then((r) => json<Conversation>(r)),
  deleteConversation: (clientId: string, id: string) =>
    fetch(`/api/conversations/${id}?client_id=${clientId}`, { method: 'DELETE' }).then((r) => json<unknown>(r)),
};
