"""FastAPI app for the frontend (D-40, D-84, D-85, D-28). Local demo only (D-29): bind to 127.0.0.1, no logins.

POST /api/ask           question (+ history) -> server-sent events: one "step" per finished pipeline step, then
                        one "card" (verdict card + reasoning lines + answer graph). Rate limited (D-85).
GET  /api/health        Neo4j reachable, models loaded, Gemini key present (never the key itself).
GET  /api/traces        newest traces (developer debug page, D-28)
GET  /api/traces/{id}   one trace, every step

Run:  uv run uvicorn friday.api.app:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from friday.trace.recorder import DEFAULT_TRACE_DIR, list_traces, load_trace

RATE_LIMIT = 4  # questions per minute (D-85)
WINDOW = 60.0


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[str] = Field(default_factory=list, max_length=10)  # D-19: earlier questions of this session


class RateLimiter:
    def __init__(self, limit: int = RATE_LIMIT, window: float = WINDOW):
        self.limit, self.window = limit, window
        self.times: deque[float] = deque()
        self.lock = threading.Lock()

    def allow(self) -> tuple[bool, float]:
        now = time.monotonic()
        with self.lock:
            while self.times and now - self.times[0] > self.window:
                self.times.popleft()
            if len(self.times) >= self.limit:
                return False, round(self.window - (now - self.times[0]), 1)
            self.times.append(now)
            return True, 0.0


class Runtime:
    """Everything expensive is created once at start-up: Neo4j driver, models, Gemini client."""

    def __init__(self):
        self.driver = None
        self.chain = None
        self.session = None
        self.lock = threading.Lock()  # one question at a time: the models and the session are shared
        self.error: str | None = None

    def start(self):
        try:
            from neo4j import GraphDatabase

            from friday.config.settings import load_settings
            from friday.pipeline.chain import Chain

            s = load_settings()
            self.driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
            self.driver.verify_connectivity()
            self.session = self.driver.session()
            self.chain = Chain(self.session)
            # warm the local models so the first question is not slow
            self.chain.guards.run("What is the minimum yield strength of Fe 500D?")
            self.chain.retriever.retrieve(self.session, "warm up", top=1)
        except Exception as e:  # reported by /api/health; /api/ask refuses until fixed
            self.error = f"{type(e).__name__}: {e}"

    def stop(self):
        if self.session:
            self.session.close()
        if self.driver:
            self.driver.close()


def create_app(runtime: Runtime | None = None, limiter: RateLimiter | None = None) -> FastAPI:
    rt = runtime or Runtime()
    rl = limiter or RateLimiter()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if runtime is None:
            rt.start()
        yield
        rt.stop()

    app = FastAPI(title="FRIDAY", version="3.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health():
        return {
            "ok": rt.chain is not None and rt.error is None,
            "error": rt.error,
            "neo4j": rt.driver is not None,
            "rate_limit_per_minute": rl.limit,
        }

    @app.post("/api/ask")
    def ask(req: AskRequest):
        if rt.chain is None:
            raise HTTPException(503, f"FRIDAY is not ready: {rt.error or 'starting up'}")
        allowed, wait = rl.allow()
        if not allowed:
            raise HTTPException(429, f"Too many questions: please wait {wait:.0f} seconds (limit {rl.limit} a minute).")

        def events():
            with rt.lock:
                try:
                    for ev in rt.chain.stream(req.question, req.history):
                        yield f"event: {ev['type']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                except Exception as e:  # the page gets a clean error; the trace has the details
                    err = {
                        "type": "error",
                        "message": "Something went wrong while answering.",
                        "detail": type(e).__name__,
                    }
                    yield f"event: error\ndata: {json.dumps(err)}\n\n"

        return StreamingResponse(
            events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        )

    @app.get("/api/traces")
    def traces(n: int = 20):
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
        except FileNotFoundError as e:
            raise HTTPException(404, str(e)) from e

    return app


app = create_app()
