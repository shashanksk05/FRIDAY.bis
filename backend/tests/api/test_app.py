import json

from fastapi.testclient import TestClient

from friday.api.app import RateLimiter, Runtime, create_app


class FakeChain:
    def stream(self, question, history):
        yield {"type": "step", "node": "guards", "label": "Checking your question", "line": "Checked the question"}
        yield {"type": "card", "card": {"status": "answered", "verdict": f"echo: {question}", "history": history}}


def _client(limit=4):
    rt = Runtime()
    rt.chain, rt.driver = FakeChain(), object()
    rt.stop = lambda: None
    return TestClient(create_app(rt, RateLimiter(limit=limit)))


def _events(body: str):
    return [json.loads(block.split("data: ", 1)[1]) for block in body.strip().split("\n\n")]


def test_health_never_shows_secrets():
    with _client() as c:
        body = c.get("/api/health").json()
    assert body["ok"] and "key" not in json.dumps(body).lower()


def test_ask_streams_steps_then_card():
    with _client() as c:
        r = c.post("/api/ask", json={"question": "Fe 500D yield?", "history": ["earlier"]})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    events = _events(r.text)
    assert [e["type"] for e in events] == ["step", "card"]
    assert events[1]["card"]["verdict"] == "echo: Fe 500D yield?" and events[1]["card"]["history"] == ["earlier"]


def test_rate_limit():
    with _client(limit=2) as c:
        codes = [c.post("/api/ask", json={"question": "q"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_not_ready_and_validation():
    rt = Runtime()
    rt.error, rt.stop = "Neo4j down", lambda: None
    with TestClient(create_app(rt)) as c:
        assert c.post("/api/ask", json={"question": "q"}).status_code == 503
        assert c.post("/api/ask", json={"question": ""}).status_code == 422


def test_unknown_trace_is_404():
    with _client() as c:
        assert c.get("/api/traces/nonexistent-id").status_code == 404
