from types import SimpleNamespace

from friday.eval import intent as ev
from friday.intent.schema import Intent

QS = [{"id": f"G{i}", "question": f"q{i}", "intent": "limit", "category": "steel"} for i in range(1, 5)]


def _fake(replies):
    calls = []

    def classify(question, client, history, models):
        calls.append(question)
        kind = replies.pop(0)
        if kind == "ok":
            return SimpleNamespace(
                value=Intent(intent="limit", category="steel"), attempts=[{"status": "ok", "ms": 10}]
            )
        err = "ClientError: 429 RESOURCE_EXHAUSTED per day" if kind == "quota" else "invalid reply"
        return SimpleNamespace(value=None, attempts=[{"status": "error", "ms": 5, "error": err}])

    return classify, calls


def test_stops_on_quota_and_resumes(tmp_path, monkeypatch):
    progress = tmp_path / "p.jsonl"
    fake, calls = _fake(["ok", "quota", "ok", "ok", "ok"])
    monkeypatch.setattr(ev, "classify", fake)
    first = ev.run_intent(None, QS, "m", progress)
    assert calls == ["q1", "q2"] and first["scored"] == 1 and first["pending"] == 3
    second = ev.run_intent(None, QS, "m", progress)  # resumes: q1 not asked again, q2 retried
    assert calls == ["q1", "q2", "q2", "q3", "q4"] and second["scored"] == 4 and second["intent_acc"] == 100.0


def test_invalid_reply_counts_against_model(tmp_path, monkeypatch):
    fake, _ = _fake(["bad", "ok", "ok", "ok"])
    monkeypatch.setattr(ev, "classify", fake)
    res = ev.run_intent(None, QS, "m", tmp_path / "p.jsonl")
    assert res["scored"] == 4 and res["valid_json"] == 75.0


def test_sample_is_fixed():
    assert ev.sample(QS, 2) == ev.sample(QS, 2) and len(ev.sample(QS, 2)) == 2
