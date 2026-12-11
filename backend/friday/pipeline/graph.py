"""The pipeline as a LangGraph state graph (D-15 as amended by D-83). One node per step; each node writes one trace
step (D-28) and one plain-language reasoning line (D-17), and can be streamed to the page as it finishes (D-84).

guards ─▶ intent ─▶ resolve ─▶ search ─▶ templates ─▶ assemble ─▶ answer ─▶ factcheck ─▶ card
   │         │                                                       ▲   │           │
   └─────────┴──▶ (refused) END              (retry / escalate) ─────┘   └──▶ couldn't confirm END
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from friday.factcheck.check import fact_check
from friday.guards.run import REFUSALS, Guards, final_topic_decision
from friday.intent.classify import classify
from friday.intent.resolve import GraphIndex, resolve
from friday.intent.templates import run_templates
from friday.llm.answer import generate
from friday.llm.client import ESCALATION, PRIMARY, GeminiClient
from friday.retrieval.assemble import assemble
from friday.retrieval.retrieve import Retriever
from friday.trace.recorder import Trace

COULDNT_CONFIRM = (
    "FRIDAY couldn't confirm an answer from its data this time. Please try rephrasing, or ask "
    "about a specific product, grade or rule."
)
EXTRA_TEMPLATE_RECORDS = 6
ANSWER_PLAN = [(PRIMARY, PRIMARY, ESCALATION), (PRIMARY,), (ESCALATION,)]  # D-81/D-82

LABELS = {  # what the page shows while a step runs (D-17, D-84)
    "guards": "Checking your question",
    "intent": "Understanding what you're asking",
    "resolve": "Matching names to the standards",
    "search": "Searching the standards",
    "templates": "Looking up exact values",
    "assemble": "Gathering the complete records",
    "answer": "Writing the answer",
    "factcheck": "Checking every fact against the data",
    "card": "Preparing your answer",
}


class State(TypedDict, total=False):
    question: str
    history: list[str]
    today: str
    text: str
    guard: Any
    intent: Any
    resolved: Any
    hits: list
    extra: list[str]
    assembly: Any
    attempt: int
    errors: list[str] | None
    answer: Any
    fc: Any
    card: Any
    steps: list[str]  # plain-language reasoning lines (D-17)


@dataclass
class Deps:
    session: Any
    client: GeminiClient
    guards: Guards
    retriever: Retriever
    index: GraphIndex
    trace: Trace


def _step(deps: Deps, state: State, name: str, line: str | None) -> dict:
    steps = list(state.get("steps", []))
    if line:
        steps.append(line)
    return {"steps": steps}


def build_graph(deps: Deps):
    from friday.pipeline.card import Card, build_card

    t = deps.trace

    def guards(state: State) -> dict:
        with t.step("guards") as out:
            g = deps.guards.run(state["question"])
            history = deps.guards.clean_history(state["history"]) if g.allowed else []
            out.update(verdict=g.verdict, details=g.details, history_kept=len(history))
        t.question = g.text or "(blocked before redaction)"  # only the redacted text reaches the trace (D-27)
        upd = {"guard": g, "text": g.text, "history": history}
        if not g.allowed:
            upd["card"] = Card("refused", g.message)
            return upd | _step(deps, state, "guards", "Stopped: the question is outside what FRIDAY can answer")
        pii = g.details.get("pii_redacted")
        note = " (personal details removed)" if pii else ""
        return upd | _step(deps, state, "guards", f"Checked the question: safe and on topic{note}")

    def intent(state: State) -> dict:
        with t.step("intent") as out:
            res = classify(state["text"], deps.client, state["history"])
            out.update(attempts=res.attempts, intent=res.value.model_dump() if res.value else None)
        if not final_topic_decision(state["guard"], res.value):
            return {"intent": res.value, "card": Card("refused", REFUSALS["off_topic"])} | _step(
                deps, state, "intent", "Stopped: FRIDAY answers only BIS cement, steel and gold questions"
            )
        i = res.value
        about = ", ".join([*i.grades, i.product] if i.product else i.grades) or i.topic
        return {"intent": i} | _step(
            deps,
            state,
            "intent",
            f"Understood: a {i.intent} question about {i.category}" + (f" ({about})" if about else ""),
        )

    def resolve_node(state: State) -> dict:
        with t.step("resolve") as out:
            r = resolve(state["intent"], deps.index, " ".join([*state["history"], state["text"]]))
            out.update(resolved=r.__dict__)
        names = [deps.index.standards[s]["is_number"] for s in r.standard_ids if s in deps.index.standards]
        line = f"Matched {', '.join(dict.fromkeys(names))}" if names else None
        if r.unmatched_grades:
            line = (line + "; " if line else "") + f"not in the data: {', '.join(r.unmatched_grades)}"
        return {"resolved": r} | _step(deps, state, "resolve", line)

    def search(state: State) -> dict:
        with t.step("search") as out:
            hits, rtrace = deps.retriever.retrieve(
                deps.session, " ".join([*state["history"][-1:], state["text"]]), top=3
            )
            out.update(rtrace)
        return {"hits": hits} | _step(deps, state, "search", f"Searched the standards: {len(hits)} best matches")

    def templates(state: State) -> dict:
        with t.step("templates") as out:
            rows = run_templates(deps.session, state["intent"], state["resolved"], state["today"])
            extra = list(dict.fromkeys(r["record_id"] for r in rows if not r["record_id"].startswith("std:")))
            out.update(rows=len(rows), extra_records=extra[:EXTRA_TEMPLATE_RECORDS])
        return {"extra": extra[:EXTRA_TEMPLATE_RECORDS]} | _step(deps, state, "templates", None)

    def assemble_node(state: State) -> dict:
        r, hits = state["resolved"], state["hits"]
        with t.step("assemble") as out:
            a = assemble(
                deps.session,
                [h.record_id for h in hits],
                named=r.standard_ids,
                focus_grades=r.grade_ids,
                unmatched=r.unmatched_grades,
                today=state["today"],
                scores={h.record_id: h.score for h in hits},
                extra_ids=state["extra"],
            )
            out.update(records=[x.id for x in a.records], context_chars=len(a.context), unmatched=a.unmatched)
        return {"assembly": a, "attempt": 0, "errors": None} | _step(
            deps,
            state,
            "assemble",
            "Gathered the complete records: " + "; ".join(list(dict.fromkeys(x.title for x in a.records))[:4]),
        )

    def answer(state: State) -> dict:
        n = state["attempt"] + 1
        models = ANSWER_PLAN[n - 1]
        with t.step(f"answer_{n}", retry_errors=state["errors"], models=models) as out:
            res = generate(
                state["text"],
                state["assembly"].context,
                deps.client,
                state["history"],
                state["errors"],
                models=models,
                today=state["today"],
            )
            out.update(attempts=res.attempts, answer=res.value.model_dump() if res.value else None)
        return {"attempt": n, "answer": res.value, "fc": None}

    def factcheck(state: State) -> dict:
        n = state["attempt"]
        with t.step(f"factcheck_{n}") as out:
            fc = fact_check(state["answer"], state["assembly"].records, state["text"])
            out.update(kept=len(fc.kept), removed=fc.errors(), verdict_ok=fc.verdict.ok)
        if fc.verdict.ok:
            removed = f"; {len(fc.removed)} unconfirmed claim(s) removed" if fc.removed else ""
            return {"fc": fc} | _step(deps, state, "factcheck", f"Checked: every fact matches its source ✓{removed}")
        return {"fc": fc, "errors": fc.errors()}

    def couldnt(state: State) -> dict:
        return {"card": Card("couldnt_confirm", COULDNT_CONFIRM)} | _step(
            deps, state, "factcheck", "Could not confirm an answer from the data"
        )

    def card(state: State) -> dict:
        with t.step("card") as out:
            c = build_card(state["assembly"], state["answer"], state["fc"])
            out.update(
                card={k: v for k, v in c.to_dict().items() if k != "graph"}, graph_nodes=len(c.graph.get("nodes", []))
            )
        return {"card": c}

    g = StateGraph(State)
    for name, fn in [
        ("guards", guards),
        ("intent", intent),
        ("resolve", resolve_node),
        ("search", search),
        ("templates", templates),
        ("assemble", assemble_node),
        ("answer", answer),
        ("factcheck", factcheck),
        ("couldnt", couldnt),
        ("card", card),
    ]:
        g.add_node(name, fn)
    g.add_edge(START, "guards")
    g.add_conditional_edges("guards", lambda s: END if s.get("card") else "intent")
    g.add_conditional_edges("intent", lambda s: END if s.get("card") else "resolve")
    for a, b in [("resolve", "search"), ("search", "templates"), ("templates", "assemble"), ("assemble", "answer")]:
        g.add_edge(a, b)

    def after_answer(s: State) -> str:
        if s.get("answer") is not None:
            return "factcheck"
        return "answer" if s["attempt"] < len(ANSWER_PLAN) else "couldnt"

    def after_check(s: State) -> str:
        if s["fc"].verdict.ok:
            return "card"
        return "answer" if s["attempt"] < len(ANSWER_PLAN) else "couldnt"

    g.add_conditional_edges("answer", after_answer)
    g.add_conditional_edges("factcheck", after_check)
    g.add_edge("couldnt", END)
    g.add_edge("card", END)
    return g.compile()


def initial_state(question: str, history: list[str] | None, today: str | None) -> State:
    return {
        "question": question,
        "history": list(history or [])[-3:],
        "today": today or dt.date.today().isoformat(),
        "steps": [],
    }
