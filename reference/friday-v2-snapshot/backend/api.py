import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend import guardrails as gr
from backend.config import get_config
from backend.llm import start_llm
from backend.rag import Friday
from backend.data import load_domains, load_standards
from backend.cache import MemoryCache, answer_key, build_cache
from backend.persistence import FileChatStore, build_persistence, valid_id
from backend.uploads import MAX_BYTES, UPLOAD_RATE, UploadError, UploadManager, uploads_enabled
from backend.viz import chart_payload, graph_model

logging.basicConfig(level=logging.WARNING, format="[%(name)s] %(levelname)s %(message)s")
log = logging.getLogger("friday")
log.setLevel(logging.INFO)  # FRIDAY's own lines (startup status, each question's path); libraries stay quiet

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
DIST = Path(os.getenv("FRONTEND_DIST") or FRONTEND / "dist")   # built by `npm run build`
state: dict = {}
# Defaults until start-up picks Redis or memory (tests use these as they are).
state.update(cache=MemoryCache(), limiter=gr.RateLimiter(), upload_limiter=gr.RateLimiter(*UPLOAD_RATE),
             chats=FileChatStore(), services={})


@asynccontextmanager
async def lifespan(app: FastAPI):
    from backend.embeddings import Embedder
    from backend.stores import build_store
    from backend.vector_cache import CachedEmbedder

    cfg = get_config()
    docs, chats, mongo_note = build_persistence(cfg)
    cache, chat_limiter, up_limiter, redis_note = build_cache(cfg, UPLOAD_RATE)
    embedder = CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model)
    uploads = UploadManager(None, embedder, load_standards(), cfg.embed_model, docs)
    store, note = build_store(cfg, embedder, uploads.uploaded())
    uploads.store = store
    llm, llm_status = start_llm(cfg)
    state.update(cache=cache, limiter=chat_limiter, upload_limiter=up_limiter, chats=chats,
                 services={"documents": docs.name, "history": chats.name, "cache": cache.name,
                           "mongodb": mongo_note, "redis": redis_note})
    log.info("%s | %s", mongo_note, redis_note)
    state.update(friday=Friday(store, embedder, llm), uploads=uploads, note=note, llm=llm.label if llm else False,
                 llm_status=llm_status)
    log.info("backend=%s | %s | llm=%s (%s)", store.name, note, llm.label if llm else "off", llm_status["message"])
    log.info("vector cache: %d reused, %d newly embedded (%s)", embedder.hits, embedder.misses, embedder.path)
    yield


app = FastAPI(title="FRIDAY - BIS Made Easy", lifespan=lifespan)


class Turn(BaseModel):
    role: Literal["user", "assistant"]   # no "system" turns: the browser must not be able to inject instructions
    content: str = Field(max_length=6000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)  # the guardrail gives a friendly reply above 1000 chars
    history: list[Turn] = Field(default_factory=list, max_length=20)
    k: int = Field(4, ge=1, le=10)
    domain: Literal["cement", "steel", "isi", "uploads"] | None = None
    # optional chat history: both are random hex ids made by the browser
    conversation_id: str | None = Field(None, max_length=32)
    client_id: str | None = Field(None, max_length=32)


@app.get("/api/health")
def health():
    f = state.get("friday")
    return {"ok": f is not None, "backend": f.store.name if f else None,
            "note": state.get("note", ""), "llm": state.get("llm", False), "llm_status": state.get("llm_status"),
            "services": state.get("services", {}), "uploads_enabled": uploads_enabled()}


@app.post("/api/llm/check")
def llm_check():
    """Re-read the key from .env and test it again (after fixing a key or waiting out a quota)."""
    f = state.get("friday")
    if f is None:
        raise HTTPException(503, "FRIDAY is still starting")
    llm, status = start_llm(get_config(reload=True))
    f.llm = llm
    state.update(llm=llm.label if llm else False, llm_status=status)
    return {"llm": state["llm"], "llm_status": status}


def _data_version() -> str:
    m = state.get("uploads")
    return m.version if m else "base"


@app.post("/api/chat")
def chat(req: ChatRequest, request: Request):
    client = request.client.host if request.client else "unknown"
    if not state["limiter"].allow(client):
        return {"answer": gr.REFUSALS["rate"], "blocked_by": "rate", "note": "", "disclaimer": "", "query_used": "",
                "sources": [], "graph": {"standards": [], "links": []}, "charts": {"strength": None, "compare": []}}

    # A stand-alone question (no earlier turns) can be answered from the cache.
    key = None if req.history else answer_key(_data_version(), state.get("llm"), req.message, req.k, req.domain)
    out = state["cache"].get(key) if key else None
    if out is not None:
        out["cached"] = True
    else:
        out = _answer(req)
        if key and not out["blocked_by"] and not out["note"]:
            state["cache"].set(key, out)
        out["cached"] = False

    if valid_id(req.client_id) and valid_id(req.conversation_id) and out["blocked_by"] != "rate":
        question = gr.redact_pii(gr.normalise(req.message))[0]   # history never stores personal data
        try:
            state["chats"].append(req.client_id, req.conversation_id,
                                  {"question": question, "response": out, "at": time.time()}, question)
        except Exception as e:  # noqa: BLE001 - losing history must not lose the answer
            log.warning("could not save chat history: %s", type(e).__name__)
    return out


def _answer(req: ChatRequest) -> dict:
    ans = state["friday"].ask(req.message, [t.model_dump() for t in req.history], k=req.k, domain=req.domain)
    shown = [g["std"]["id"] for g in ans.graph]
    return {
        "answer": ans.text,
        "blocked_by": ans.blocked_by,
        "note": ans.note,
        "disclaimer": "" if ans.blocked_by else gr.DISCLAIMER,
        "redacted": ans.redactions,
        "query_used": ans.query_used,
        "sources": [
            {"n": i, "id": c["id"], "standard_id": c["standard_id"], "section": c["section"],
             "text": c["text"], "score": round(float(c.get("score", 0)), 3), "uploaded": c.get("domain") == "uploads"}
            for i, c in enumerate(ans.chunks, 1)
        ],
        "graph": graph_model(ans.graph, shown[:2]),
        "charts": chart_payload(ans.graph),
    }


@app.get("/api/conversations")
def list_conversations(client_id: str):
    return state["chats"].list(client_id) if valid_id(client_id) else []


@app.get("/api/conversations/{conv_id}")
def get_conversation(conv_id: str, client_id: str):
    c = state["chats"].get(client_id, conv_id)
    if not c:
        raise HTTPException(404, "Conversation not found.")
    return {k: c.get(k) for k in ("id", "title", "updated_at", "messages")}


@app.delete("/api/conversations/{conv_id}")
def delete_conversation(conv_id: str, client_id: str):
    if not state["chats"].delete(client_id, conv_id):
        raise HTTPException(404, "Conversation not found.")
    return {"deleted": conv_id}


@app.get("/api/standards")
def standards():
    return [{"id": s["id"], "number": s["number"], "title": s["title"], "year": s["year"],
             "product": s["product"], "domain": s["domain"], "kind": s.get("kind", "standard")} for s in load_standards()]


@app.get("/api/examples")
def examples():
    """A few sample questions per dataset, mixed together (no dataset names are shown in the UI)."""
    per = [d.get("examples", [])[:2] for d in load_domains()]
    out = [q for group in zip(*[g + [None] * (2 - len(g)) for g in per]) for q in group if q]
    return out[:6]


def _uploads() -> UploadManager:
    if not uploads_enabled():
        raise HTTPException(403, "PDF uploads are switched off on this server (UPLOADS_ENABLED=false).")
    m = state.get("uploads")
    if m is None:
        raise HTTPException(503, "FRIDAY is still starting")
    return m


@app.get("/api/documents")
def list_documents():
    return {"enabled": uploads_enabled(), "documents": state["uploads"].list() if state.get("uploads") else []}


@app.post("/api/documents")
def upload_document(request: Request, file: UploadFile = File(...), title: str = Form("", max_length=120)):
    m = _uploads()
    client = request.client.host if request.client else "unknown"
    if not state["upload_limiter"].allow(client):
        raise HTTPException(429, "Too many uploads. Please wait a few minutes and try again.")
    data = file.file.read(MAX_BYTES + 1)
    try:
        doc = m.add(data, file.filename or "document.pdf", title)
    except UploadError as e:
        raise HTTPException(400, str(e)) from e
    log.info("upload added: %s (%s pages, %s chunks)", doc["id"], doc["pages"], doc["chunks"])
    return doc


@app.delete("/api/documents/{key}")
def delete_document(key: str):
    if not _uploads().remove(key):
        raise HTTPException(404, "No uploaded document with that key.")
    return {"deleted": key}


NOT_BUILT = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>FRIDAY</title></head>
<body style="font-family:system-ui,sans-serif;max-width:640px;margin:60px auto;line-height:1.6;color:#0F172A">
<h2 style="color:#115E59">FRIDAY's web app has not been built yet</h2>
<p>The API is running. The React frontend needs one build (Node.js 18 or newer):</p>
<pre style="background:#F1F5F9;padding:14px;border-radius:10px">cd frontend
npm install
npm run build</pre>
<p>Then reload this page. While developing, <code>npm run dev</code> serves it on
<a href="http://localhost:5173">localhost:5173</a> with live reload.</p></body></html>"""


@app.get("/")
def index():
    page = DIST / "index.html"
    return FileResponse(page) if page.exists() else HTMLResponse(NOT_BUILT)


if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")
