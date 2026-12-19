"""FastAPI app for the frontend (D-40, D-84, D-85, D-28, D-86..D-88). Local demo only (D-29): no logins.

Ask
  POST   /api/ask                    {question, session_id?} -> server-sent events (see below). Rate limited (D-85).
Sessions (D-87, D-88: in memory, 24 h idle)
  POST   /api/sessions               new empty session -> {session_id}
  GET    /api/sessions/{id}          its questions (redacted) and the merged graph, every node tagged by question
  DELETE /api/sessions/{id}          forget it now
Knowledge graph (D-77, D-78, D-86)
  GET    /api/graph                  overview: standards, grades, orders, entries, rules, amendments, test methods
  GET    /api/graph/node?id=…        one node: data, source document, neighbour counts (the click panel)
  GET    /api/graph/expand?id=…      a node's neighbours, requirement lines included
Debug (D-28)
  GET    /api/health                 Neo4j, models and graph ready (never the key)
  GET    /api/traces?n=20            newest traces
  GET    /api/traces/{id}            one trace, every step

/api/ask events, in order:
  session  {session_id, new}         new=true when the request had no (or an expired) session id
  queued   {}                        only if another question is being answered; FRIDAY answers one at a time
  step     {node, label, line}       one per finished pipeline step (D-17 reasoning line, may be null)
  card     {card}                    the verdict card (friday.pipeline.card) with its answer graph and question_n
  error    {message, detail}         instead of a card if something broke
A ": keep-alive" comment is sent every 10 s while a step runs, so a slow Gemini call never looks like a dead link.
The question keeps running if the page disconnects: its trace and its place in the session are still saved.

Run:  uv run uvicorn friday.api.app:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import asyncio
import json
import math
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from friday.api.sessions import SessionStore
from friday.trace.recorder import DEFAULT_TRACE_DIR, list_traces, load_trace

RATE_LIMIT = 4  # questions per minute per client (D-85)
WINDOW = 60.0
KEEPALIVE = 10.0
MAX_BODY = 16 * 1024
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
_DONE = object()


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # earlier questions come from the session, never from the page
    question: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{32}$")


class RateLimiter:
    def __init__(self, limit: int = RATE_LIMIT, window: float = WINDOW):
        self.limit, self.window = limit, window
        self.times: dict[str, deque[float]] = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, client: str = "") -> tuple[bool, float]:
        now = time.monotonic()
        with self.lock:
            q = self.times[client]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False, round(self.window - (now - q[0]), 1)
            q.append(now)
            return True, 0.0


def wait_for_neo4j(driver, tries: int = 60, pause: float = 3.0, sleep=time.sleep):
    """Retry until Neo4j accepts connections (about 3 minutes). When Docker Desktop restarts it starts every
    container at once and ignores depends_on, so the backend can come up before Neo4j listens on bolt; one failed
    try used to leave the backend broken until restarted by hand. Wrong passwords fail at once, not after 3 min."""
    from neo4j.exceptions import AuthError

    for attempt in range(tries):
        try:
            driver.verify_connectivity()
            return
        except AuthError:
            raise
        except Exception:
            if attempt == tries - 1:
                raise
            sleep(pause)


class Runtime:
    """Everything expensive is created once at start-up: Neo4j driver, models, Gemini client."""

    def __init__(self):
        self.driver = None
        self.chain = None
        self.graph = None  # friday.api.graphview.GraphView
        self.session = None
        self.lock = threading.Lock()  # one question at a time: the models and the Neo4j session are shared
        self.error: str | None = None

    def start(self):
        try:
            from neo4j import GraphDatabase

            from friday.api.graphview import GraphView
            from friday.config.settings import load_settings
            from friday.pipeline.chain import Chain

            s = load_settings()
            self.driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
            wait_for_neo4j(self.driver)
            self.session = self.driver.session()
            self.chain = Chain(self.session)
            self.graph = GraphView(self.driver)
            # warm the local models and the overview so the first request is not slow
            self.chain.guards.run("What is the minimum yield strength of Fe 500D?")
            self.chain.retriever.retrieve(self.session, "warm up", top=1)
            self.graph.overview()
        except Exception as e:  # reported by /api/health; /api/ask refuses until fixed
            self.error = f"{type(e).__name__}: {e}"

    def stop(self):
        if self.session:
            self.session.close()
        if self.driver:
            self.driver.close()


def sse(kind: str, data: dict) -> str:
    return f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def create_app(
    runtime: Runtime | None = None, limiter: RateLimiter | None = None, sessions: SessionStore | None = None
) -> FastAPI:
    rt = runtime or Runtime()
    rl = limiter or RateLimiter()
    store = sessions or SessionStore()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if runtime is None:
            await asyncio.to_thread(rt.start)
        yield
        rt.stop()

    app = FastAPI(title="FRIDAY", version="3.1", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"]
    )

    @app.middleware("http")
    async def body_limit(request: Request, call_next):
        size = request.headers.get("content-length")
        if size and size.isdigit() and int(size) > MAX_BODY:
            return JSONResponse({"detail": f"Request body too large (limit {MAX_BODY // 1024} KB)."}, 413)
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        # never echo the submitted body back: it can be huge, and it can hold personal data (D-27)
        return JSONResponse({"detail": [{"loc": e.get("loc"), "msg": e.get("msg")} for e in exc.errors()]}, 422)

    def need_ready():
        if rt.chain is None:
            raise HTTPException(503, f"FRIDAY is not ready: {rt.error or 'starting up'}")

    def need_graph():
        if rt.graph is None:
            raise HTTPException(503, f"The graph is not ready: {rt.error or 'starting up'}")

    # ------------------------------------------------------------------------------------------------ health
    @app.get("/api/health")
    def health():
        return {
            "ok": rt.chain is not None and rt.error is None,
            "error": rt.error,
            "neo4j": rt.driver is not None,
            "graph": rt.graph is not None,
            "busy": rt.lock.locked(),
            "rate_limit_per_minute": rl.limit,
        }

    # ------------------------------------------------------------------------------------------------ ask
    @app.post("/api/ask")
    async def ask(req: AskRequest, request: Request):
        need_ready()
        allowed, wait = rl.allow(request.client.host if request.client else "")
        if not allowed:
            secs = max(1, math.ceil(wait))
            raise HTTPException(
                429,
                f"Too many questions: please wait {secs} seconds (limit {rl.limit} a minute).",
                headers={"Retry-After": str(secs)},
            )
        session = store.get(req.session_id)
        new = session is None
        if new:
            session = store.create()
        history = session.history()
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def put(item):
            loop.call_soon_threadsafe(queue.put_nowait, item)

        def work():
            # runs to the end even if the page goes away, so the lock is always released and the trace saved
            with rt.lock:
                try:
                    for ev in rt.chain.stream(req.question, history):
                        if ev["type"] == "card":
                            card = ev["card"]
                            if rt.graph is not None:
                                rt.graph.enrich(card)
                            card["question_n"] = store.add(session.id, card)
                        put(ev)
                except Exception as e:  # the page gets a clean error; the trace has the details
                    put(
                        {
                            "type": "error",
                            "message": "Something went wrong while answering.",
                            "detail": type(e).__name__,
                        }
                    )
                finally:
                    put(_DONE)

        async def events():
            yield sse("session", {"type": "session", "session_id": session.id, "new": new})
            if rt.lock.locked():
                yield sse("queued", {"type": "queued"})
            threading.Thread(target=work, name="friday-ask", daemon=True).start()
            while True:
                try:
                    ev = await asyncio.wait_for(queue.get(), KEEPALIVE)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                if ev is _DONE:
                    return
                yield sse(ev["type"], ev)

        return StreamingResponse(
            events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        )

    # ------------------------------------------------------------------------------------------------ sessions
    @app.post("/api/sessions")
    def new_session():
        return {"session_id": store.create().id}

    @app.get("/api/sessions/{sid}")
    def get_session(sid: str):
        view = store.view(sid)
        if view is None:
            raise HTTPException(404, "No session with that id (sessions end after 24 hours without use).")
        return view

    @app.delete("/api/sessions/{sid}")
    def delete_session(sid: str):
        if not store.delete(sid):
            raise HTTPException(404, "No session with that id.")
        return {"deleted": sid}

    # ------------------------------------------------------------------------------------------------ graph
    @app.get("/api/graph")
    def graph_overview():
        need_graph()
        return rt.graph.overview()

    @app.get("/api/graph/node")
    def graph_node(id: str = Query(min_length=1, max_length=200)):  # noqa: A002 - the public query name
        need_graph()
        node = rt.graph.node(id)
        if node is None:
            raise HTTPException(404, "No node with that id.")
        return node

    @app.get("/api/graph/expand")
    def graph_expand(id: str = Query(min_length=1, max_length=200)):  # noqa: A002
        need_graph()
        out = rt.graph.expand(id)
        if out is None:
            raise HTTPException(404, "No node with that id.")
        return out

    # ------------------------------------------------------------------------------------------------ traces
    @app.get("/api/traces")
    def traces(n: int = Query(20, ge=1, le=100)):
        out = []
        for path in list_traces(DEFAULT_TRACE_DIR)[:n]:
            t = json.loads(path.read_text())
            status = next((s["output"].get("card", {}).get("status") for s in t["steps"] if s["name"] == "card"), None)
            out.append(
                {
                    "id": t["id"],
                    "question": t.get("question"),
                    "total_ms": t.get("total_ms"),
                    "steps": [s["name"] for s in t["steps"]],
                    "status": status,
                }
            )
        return out

    @app.get("/api/traces/{trace_id}")
    def trace(trace_id: str):
        try:
            return load_trace(trace_id, DEFAULT_TRACE_DIR)
        except (FileNotFoundError, ValueError) as e:
            raise HTTPException(404, "No trace with that id.") from e

    return app


app = create_app()
