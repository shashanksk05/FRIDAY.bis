"""Optional MongoDB (uploads + chat history) and Redis (answer cache + rate limits), and their fallbacks."""
import uuid
from types import SimpleNamespace

import fakeredis
import mongomock
import pytest
from fastapi.testclient import TestClient

from backend import api
from backend.cache import MemoryCache, RedisCache, RedisRateLimiter, answer_key, build_cache
from backend.persistence import (FileChatStore, FileDocStore, MongoChatStore, MongoDocStore,
                                 build_persistence)
from tests.test_core import make_friday

hexid = lambda: uuid.uuid4().hex


def cfg(**kw):
    return SimpleNamespace(**({"mongodb_uri": "", "mongodb_db": "friday", "redis_url": ""} | kw))


@pytest.fixture(params=["files", "mongo"])
def stores(request, tmp_path):
    if request.param == "files":
        return FileDocStore(tmp_path / "up"), FileChatStore(tmp_path / "hist")
    db = mongomock.MongoClient()["friday"]
    return MongoDocStore(db), MongoChatStore(db)


def test_doc_store_roundtrip(stores):
    docs, _ = stores
    key = hexid()[:12]
    docs.put({"key": key, "id": "Uploaded: x", "title": "x"})
    assert [d["key"] for d in docs.all()] == [key]
    docs.delete(key)
    assert docs.all() == []


def test_chat_store(stores):
    _, chats = stores
    me, other, conv = hexid(), hexid(), hexid()
    chats.append(me, conv, {"question": "q1", "response": {"answer": "a1"}}, "First question")
    chats.append(me, conv, {"question": "q2", "response": {"answer": "a2"}}, "ignored")
    [summary] = chats.list(me)
    assert summary["title"] == "First question" and summary["messages"] == 2
    assert [m["question"] for m in chats.get(me, conv)["messages"]] == ["q1", "q2"]
    assert chats.list(other) == [] and chats.get(other, conv) is None   # another browser cannot see it
    assert chats.get(me, "../../etc") is None and chats.list("not-an-id") == []
    assert chats.delete(me, conv) and chats.list(me) == []


def test_fallbacks_when_services_are_missing_or_down():
    docs, chats, note = build_persistence(cfg())
    assert docs.name == chats.name == "Files" and "not configured" in note

    def broken(*a, **k):
        raise ConnectionError("down")
    docs, _, note = build_persistence(cfg(mongodb_uri="mongodb://nowhere"), client_factory=broken)
    assert docs.name == "Files" and "unavailable" in note
    cache, lim, up, note = build_cache(cfg(redis_url="redis://nowhere"), (5, 300), client_factory=broken)
    assert cache.name == "In-memory" and "unavailable" in note and lim.allow("x")


def test_services_used_when_reachable():
    docs, chats, note = build_persistence(cfg(mongodb_uri="mongodb://x"), client_factory=mongomock.MongoClient)
    assert docs.name == chats.name == "MongoDB" and note == "Connected to MongoDB"
    server = fakeredis.FakeServer()
    factory = lambda url, **kw: fakeredis.FakeRedis(server=server, decode_responses=True)
    cache, lim, up, note = build_cache(cfg(redis_url="redis://x"), (5, 300), client_factory=factory)
    assert cache.name == "Redis" and note == "Connected to Redis"


@pytest.mark.parametrize("make", [MemoryCache, lambda: RedisCache(fakeredis.FakeRedis(decode_responses=True))])
def test_answer_cache(make):
    c = make()
    k = answer_key("v1", "Gemini", "  Is ISI mark   MANDATORY for cement? ", 4, None)
    assert k == answer_key("v1", "Gemini", "is isi mark mandatory for cement?", 4, None)
    assert k != answer_key("v2", "Gemini", "is isi mark mandatory for cement?", 4, None)   # data changed
    assert c.get(k) is None
    c.set(k, {"answer": "yes"})
    assert c.get(k) == {"answer": "yes"}
    c.set(k, {"answer": "old"}, ttl=-1) if isinstance(c, MemoryCache) else None
    if isinstance(c, MemoryCache):
        assert c.get(k) is None   # expired


def test_redis_rate_limiter_is_shared_and_survives_restart():
    server = fakeredis.FakeServer()
    a = RedisRateLimiter(fakeredis.FakeRedis(server=server), limit=2, window=60)
    b = RedisRateLimiter(fakeredis.FakeRedis(server=server), limit=2, window=60)   # second process / restart
    assert a.allow("ip", now=100) and b.allow("ip", now=101)
    assert not a.allow("ip", now=102) and not b.allow("ip", now=103)
    assert a.allow("ip", now=200)   # window passed
    assert a.allow("other", now=102)


def _client(tmp_path):
    api.state.update(friday=make_friday(), uploads=None, cache=MemoryCache(), chats=FileChatStore(tmp_path),
                     note="test", llm=False, llm_status={"provider": "Gemini", "state": "missing", "message": ""})
    return TestClient(api.app)


def test_repeat_question_is_served_from_cache(tmp_path, monkeypatch):
    c = _client(tmp_path)
    q = {"message": "What is the 28 day compressive strength of 53 grade OPC under IS 269?"}
    first = c.post("/api/chat", json=q).json()
    f, calls = api.state["friday"], []
    real = f.ask
    monkeypatch.setattr(f, "ask", lambda *a, **k: calls.append(1) or real(*a, **k))
    second = c.post("/api/chat", json=q).json()
    assert first["cached"] is False and second["cached"] is True and not calls
    assert second["answer"] == first["answer"]
    # follow-up questions (with history) always go to the pipeline
    third = c.post("/api/chat", json=q | {"history": [{"role": "user", "content": "hi"}]}).json()
    assert calls == [1] and third["cached"] is False


def test_chat_history_api(tmp_path):
    c = _client(tmp_path)
    me, conv = hexid(), hexid()
    body = {"message": "Is the ISI mark mandatory for cement? Call me on 9876543210",
            "client_id": me, "conversation_id": conv}
    assert c.post("/api/chat", json=body).json()["blocked_by"] is None
    [summary] = c.get("/api/conversations", params={"client_id": me}).json()
    assert summary["id"] == conv and "9876543210" not in summary["title"]
    full = c.get(f"/api/conversations/{conv}", params={"client_id": me}).json()
    assert full["messages"][0]["response"]["graph"]["standards"]
    assert "9876543210" not in str(full)
    assert c.get(f"/api/conversations/{conv}", params={"client_id": hexid()}).status_code == 404
    assert c.delete(f"/api/conversations/{conv}", params={"client_id": me}).status_code == 200
    assert c.get("/api/conversations", params={"client_id": me}).json() == []
