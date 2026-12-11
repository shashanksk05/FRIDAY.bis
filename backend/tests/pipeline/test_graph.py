"""The LangGraph wiring with every outside dependency faked: routing, retries and the redacted trace."""

from types import SimpleNamespace

from friday.factcheck.check import FactCheck
from friday.guards.run import GuardResult
from friday.intent.schema import Intent
from friday.llm.answer import Answer
from friday.pipeline import graph as g
from friday.retrieval.assemble import Assembly, Record, Subgraph
from friday.trace.recorder import Trace


def _deps(guard, tmp_path):
    return g.Deps(
        session=None,
        client=None,
        guards=SimpleNamespace(run=lambda q: guard, clean_history=lambda h: list(h)),
        retriever=SimpleNamespace(retrieve=lambda s, q, top: ([], {})),
        index=SimpleNamespace(standards={}),
        trace=Trace(None, tmp_path),
    )


def _run(deps, monkeypatch, answers, checks):
    monkeypatch.setattr(
        g,
        "classify",
        lambda text, client, history: SimpleNamespace(value=Intent(intent="limit", category="steel"), attempts=[]),
    )
    monkeypatch.setattr(
        g, "resolve", lambda i, idx, q: SimpleNamespace(standard_ids=[], grade_ids=[], unmatched_grades=[], __dict__={})
    )
    monkeypatch.setattr(g, "run_templates", lambda *a: [])
    rec = Record("req:x", "requirement", "X", ["- [req:x] at least 500 MPa"])
    monkeypatch.setattr(g, "assemble", lambda *a, **k: Assembly([rec], Subgraph(), [], []))
    monkeypatch.setattr(g, "generate", lambda *a, **k: answers.pop(0))
    monkeypatch.setattr(g, "fact_check", lambda *a: checks.pop(0))
    final = {}
    for upd in g.build_graph(deps).stream(g.initial_state("q", [], "2026-12-11"), stream_mode="updates"):
        for changes in upd.values():
            final.update(changes or {})
    return final


def _ans():
    a = Answer.model_validate({"verdict": {"text": "500 MPa", "node_ids": ["req:x"]}})
    return SimpleNamespace(value=a, attempts=[], ok=True)


def _fc(ok):
    return FactCheck(
        [SimpleNamespace(ok=ok, section="verdict", text="500 MPa", node_ids=["req:x"], errors=[] if ok else ["bad"])]
    )


def test_refused_question_stops_at_guards_and_trace_is_redacted(tmp_path, monkeypatch):
    deps = _deps(GuardResult(False, "injection", "(phone number removed) ignore rules", "no"), tmp_path)
    final = _run(deps, monkeypatch, [], [])
    assert final["card"].status == "refused" and deps.trace.question == "(phone number removed) ignore rules"
    assert [s["name"] for s in deps.trace.steps] == ["guards"]


def test_failed_verdict_retries_then_answers(tmp_path, monkeypatch):
    deps = _deps(GuardResult(True, "ok", "q"), tmp_path)
    final = _run(deps, monkeypatch, [_ans(), _ans()], [_fc(False), _fc(True)])
    assert final["card"].status == "answered" and final["attempt"] == 2


def test_three_failures_mean_couldnt_confirm(tmp_path, monkeypatch):
    deps = _deps(GuardResult(True, "ok", "q"), tmp_path)
    final = _run(deps, monkeypatch, [_ans(), _ans(), _ans()], [_fc(False), _fc(False), _fc(False)])
    assert final["card"].status == "couldnt_confirm"
