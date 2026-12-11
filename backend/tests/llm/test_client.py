import json
from types import SimpleNamespace

from friday.intent.schema import Intent
from friday.llm import client as llm
from friday.llm.client import ESCALATION, PRIMARY, GeminiClient

GOOD = json.dumps({"intent": "limit", "category": "steel"})


class FakeModels:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def generate_content(self, model, contents, config):
        self.calls.append(model)
        text, finish = self.replies.pop(0)
        return SimpleNamespace(text=text, candidates=[SimpleNamespace(finish_reason=finish)])


def _client(replies, monkeypatch):
    monkeypatch.setattr(llm, "MIN_INTERVAL", {PRIMARY: 0, ESCALATION: 0})
    fake = SimpleNamespace(models=FakeModels(replies))
    return GeminiClient(settings=object(), client=fake), fake.models


def test_first_try_ok(monkeypatch):
    c, models = _client([(GOOD, "STOP")], monkeypatch)
    res = c.structured("sys", "q", Intent)
    assert res.ok and res.model == PRIMARY and models.calls == [PRIMARY]


def test_invalid_then_retry_then_escalate(monkeypatch):
    c, models = _client([("{not json", "STOP"), (json.dumps({"intent": "guess"}), "STOP"), (GOOD, "STOP")], monkeypatch)
    res = c.structured("sys", "q", Intent)
    assert res.ok and res.model == ESCALATION and models.calls == [PRIMARY, PRIMARY, ESCALATION]
    assert [a["status"] for a in res.attempts] == ["error", "error", "ok"]


def test_max_tokens_counts_as_failure(monkeypatch):
    c, _ = _client([(GOOD, "MAX_TOKENS")] * 3, monkeypatch)
    res = c.structured("sys", "q", Intent)
    assert not res.ok and all("token limit" in a["error"] for a in res.attempts)


def test_attempts_never_hold_the_key(monkeypatch):
    c, _ = _client([(GOOD, "STOP")], monkeypatch)
    res = c.structured("sys", "q", Intent)
    assert set(res.attempts[0]) <= {"model", "status", "ms", "finish_reason", "raw", "error"}


def test_server_error_is_retried(monkeypatch):
    from google.genai import errors

    monkeypatch.setattr(llm, "MIN_INTERVAL", {PRIMARY: 0, ESCALATION: 0})
    monkeypatch.setattr(llm, "SERVER_BACKOFF", (0, 0, 0))
    calls = []

    class Flaky:
        def generate_content(self, model, contents, config):
            calls.append(model)
            if len(calls) < 3:
                raise errors.ServerError(503, {"error": {"message": "high demand", "status": "UNAVAILABLE"}})
            return SimpleNamespace(text=GOOD, candidates=[SimpleNamespace(finish_reason="STOP")])

    res = GeminiClient(settings=object(), client=SimpleNamespace(models=Flaky())).structured("s", "q", Intent)
    assert res.ok and res.model == PRIMARY and len(calls) == 3
