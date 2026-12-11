// GET/POST/DELETE helpers for everything except /api/ask (see ask.ts). Same-origin: nginx or the Vite
// dev server proxies /api to the backend, so no CORS and no backend host name in the page.
import type { ExpandResult, GraphNode, Health, OverviewGraph, SessionInfo } from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public retryAfter?: number,
  ) {
    super(message);
  }
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init);
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : res.statusText;
    const ra = Number(res.headers.get("Retry-After"));
    throw new ApiError(res.status, detail, Number.isFinite(ra) && ra > 0 ? ra : undefined);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => json<Health>("/health"),
  overview: () => json<OverviewGraph>("/graph"),
  node: (id: string) => json<GraphNode>(`/graph/node?id=${encodeURIComponent(id)}`),
  expand: (id: string) => json<ExpandResult>(`/graph/expand?id=${encodeURIComponent(id)}`),
  newSession: () => json<{ session_id: string }>("/sessions", { method: "POST" }),
  session: (id: string) => json<SessionInfo>(`/sessions/${id}`),
  deleteSession: (id: string) => fetch(`/api/sessions/${id}`, { method: "DELETE" }),
};
