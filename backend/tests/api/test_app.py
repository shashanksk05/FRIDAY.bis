import json
import time

from fastapi.testclient import TestClient

from friday.api.app import RateLimiter, Runtime, create_app

NODE = {
    "id": "grade:x",
    "label": "Grade",
    "title": "Fe 500D",
    "why": ["named"],
    "data": {},
    "source": {},
    "role": "named",
}


class FakeChain:
    def __init__(self, fail=False, delay=0.0):
        self.fail, self.delay, self.seen = fail, delay, []

    def stream(self, question, history):
        self.seen.append(list(history))
        yield {"type": "step", "node": "guards", "label": "Checking your question", "line": "Checked the question"}
        time.sleep(self.delay)
        if self.fail:
            raise RuntimeError("boom")
        card = {
            "status": "answered",
            "question": question,
            "verdict": f"echo: {question}",
            "graph": {"nodes": [dict(NODE)], "edges": []},
            "trace_id": "t1",
        }
        yield {"type": "card", "card": card}


class FakeGraph:
    def overview(self):
        return {"nodes": [NODE], "edges": [], "counts": {"Grade": 1}}

    def node(self, i):
        return NODE if i == "grade:x" else None

    def expand(self, i):
        return {"node_id": i, "nodes": [], "edges": []} if i == "grade:x" else None

    def enrich(self, card):
        for n in card["graph"]["nodes"]:
            n["source"] = {"file": "IS-1786.pdf"}
        return card


def _client(limit=4, chain=None):
    rt = Runtime()
    rt.chain, rt.driver, rt.graph = chain or FakeChain(), object(), FakeGraph()
    rt.stop = lambda: None
    return TestClient(create_app(rt, RateLimiter(limit=limit))), rt


def _events(body: str):
    out = []
    for block in body.strip().split("\n\n"):
        if block.startswith(":"):
            continue
        out.append(json.loads(block.split("data: ", 1)[1]))
    return out


def test_health_never_shows_secrets():
    c, _ = _client()
    with c:
        body = c.get("/api/health").json()
    assert body["ok"] and body["graph"] and "key" not in json.dumps(body).lower()


def test_ask_streams_session_steps_card_and_records_the_session():
    c, _ = _client()
    with c:
        r = c.post("/api/ask", json={"question": "Fe 500D yield?"})
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        events = _events(r.text)
        assert [e["type"] for e in events] == ["session", "step", "card"]
        sid = events[0]["session_id"]
        card = events[-1]["card"]
        assert events[0]["new"] and card["question_n"] == 1 and card["graph"]["nodes"][0]["source"]["file"]
        view = c.get(f"/api/sessions/{sid}").json()
        assert view["questions"][0]["question"] == "Fe 500D yield?"
        assert view["graph"]["nodes"][0]["questions"] == [1]


def test_follow_up_gets_history_from_the_session_only():
    chain = FakeChain()
    c, _ = _client(chain=chain)
    with c:
        sid = _events(c.post("/api/ask", json={"question": "What is IS 1786?"}).text)[0]["session_id"]
        events = _events(c.post("/api/ask", json={"question": "what grades?", "session_id": sid}).text)
        assert events[0] == {"type": "session", "session_id": sid, "new": False}
        assert chain.seen == [[], ["What is IS 1786?"]]
        view = c.get(f"/api/sessions/{sid}").json()
        assert [q["n"] for q in view["questions"]] == [1, 2]
        assert view["graph"]["nodes"][0]["questions"] == [1, 2]
        # the page cannot inject history any more
        assert c.post("/api/ask", json={"question": "q", "history": ["x"]}).status_code == 422


def test_unknown_session_starts_a_new_one():
    c, _ = _client()
    with c:
        ev = _events(c.post("/api/ask", json={"question": "q", "session_id": "0" * 32}).text)[0]
    assert ev["new"] and ev["session_id"] != "0" * 32


def test_error_releases_the_lock():
    c, rt = _client(chain=FakeChain(fail=True))
    with c:
        events = _events(c.post("/api/ask", json={"question": "q"}).text)
        assert events[-1]["type"] == "error" and "boom" not in json.dumps(events[-1])
        for _ in range(50):
            if not rt.lock.locked():
                break
            time.sleep(0.01)
        assert not rt.lock.locked()


def test_rate_limit_has_retry_after():
    c, _ = _client(limit=2)
    with c:
        rs = [c.post("/api/ask", json={"question": "q"}) for _ in range(3)]
    assert [r.status_code for r in rs] == [200, 200, 429] and int(rs[2].headers["retry-after"]) >= 1


def test_not_ready_validation_and_no_echo():
    rt = Runtime()
    rt.error, rt.stop = "Neo4j down", lambda: None
    with TestClient(create_app(rt)) as c:
        assert c.post("/api/ask", json={"question": "q"}).status_code == 503
        r = c.post("/api/ask", json={"question": "", "secret": "call 9876543210"})
        assert r.status_code == 422 and "9876543210" not in r.text
        assert c.get("/api/graph").status_code == 503
        assert c.post("/api/ask", content="x" * 20000, headers={"content-type": "application/json"}).status_code == 413


def test_graph_endpoints():
    c, _ = _client()
    with c:
        assert c.get("/api/graph").json()["counts"] == {"Grade": 1}
        assert c.get("/api/graph/node", params={"id": "grade:x"}).json()["title"] == "Fe 500D"
        assert c.get("/api/graph/node", params={"id": "nope"}).status_code == 404
        assert c.get("/api/graph/expand", params={"id": "grade:x"}).status_code == 200
        assert c.get("/api/graph/expand", params={"id": "nope"}).status_code == 404


def test_sessions_create_get_delete():
    c, _ = _client()
    with c:
        sid = c.post("/api/sessions").json()["session_id"]
        assert c.get(f"/api/sessions/{sid}").json()["questions"] == []
        assert c.delete(f"/api/sessions/{sid}").status_code == 200
        assert c.get(f"/api/sessions/{sid}").status_code == 404


def test_traces_bounds_and_unknown_trace():
    c, _ = _client()
    with c:
        assert c.get("/api/traces", params={"n": 1000}).status_code == 422
        r = c.get("/api/traces/nonexistent-id")
        assert r.status_code == 404 and "/" not in r.json()["detail"]


# ---------------------------------------------------------------------------------- start-up: wait for Neo4j
class FlakyDriver:
    def __init__(self, fail_times, exc=None):
        self.fail_times, self.calls, self.exc = fail_times, 0, exc

    def verify_connectivity(self):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise self.exc or ConnectionRefusedError("neo4j still starting")


def test_wait_for_neo4j_retries_until_it_answers():
    from friday.api.app import wait_for_neo4j

    d = FlakyDriver(fail_times=3)
    wait_for_neo4j(d, tries=10, pause=0, sleep=lambda s: None)
    assert d.calls == 4


def test_wait_for_neo4j_gives_up_after_the_last_try():
    import pytest

    from friday.api.app import wait_for_neo4j

    d = FlakyDriver(fail_times=99)
    with pytest.raises(ConnectionRefusedError):
        wait_for_neo4j(d, tries=5, pause=0, sleep=lambda s: None)
    assert d.calls == 5


def test_wait_for_neo4j_does_not_retry_a_wrong_password():
    import pytest
    from neo4j.exceptions import AuthError

    from friday.api.app import wait_for_neo4j

    d = FlakyDriver(fail_times=99, exc=AuthError("bad password"))
    with pytest.raises(AuthError):
        wait_for_neo4j(d, tries=5, pause=0, sleep=lambda s: None)
    assert d.calls == 1
