"""One question through every layer, as plain functions (the LangGraph wiring, D-15, wraps these same steps).

guards → intent (+ fail-closed topic decision) → resolve names → search + re-rank → intent templates →
assemble whole records → answer → fact check (retry once if the verdict fails) → verdict card + answer graph.
Every step is a trace step (D-28).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass, field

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


@dataclass
class Card:
    status: str  # answered | couldnt_confirm | refused
    message: str = ""
    verdict: str = ""
    explanation: list[str] = field(default_factory=list)
    what_to_do: list[str] = field(default_factory=list)
    why_sure: list[dict] = field(default_factory=list)  # records the kept claims cite (D-16 "Why we're sure")
    not_in_data: list[str] = field(default_factory=list)
    removed_claims: int = 0
    graph: dict = field(default_factory=dict)  # D-76 subgraph, pruned to cited + named nodes
    trace_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class Chain:
    def __init__(
        self,
        session,
        client: GeminiClient | None = None,
        guards: Guards | None = None,
        retriever: Retriever | None = None,
    ):
        self.ses = session
        self.client = client or GeminiClient()
        self.guards = guards or Guards()
        self.retriever = retriever or Retriever()
        self.index = GraphIndex.from_neo4j(session)

    def ask(
        self, question: str, history: list[str] | None = None, today: str | None = None, save_trace: bool = True
    ) -> Card:
        today = today or dt.date.today().isoformat()
        trace = Trace(question)
        card = self._ask(question, history or [], today, trace)
        card.trace_id = trace.id
        if save_trace:
            trace.save()
        return card

    def _ask(self, question: str, history: list[str], today: str, trace: Trace) -> Card:
        with trace.step("guards") as out:
            g = self.guards.run(question)
            out.update(verdict=g.verdict, details=g.details)
        if not g.allowed:
            return Card("refused", g.message)
        text = g.text  # normalised and redacted: the only version later steps see

        with trace.step("intent", models=self.client.__class__.__name__) as out:
            ires = classify(text, self.client, history)
            out.update(attempts=ires.attempts, intent=ires.value.model_dump() if ires.value else None)
        if not final_topic_decision(g, ires.value):
            return Card("refused", REFUSALS["off_topic"])
        intent = ires.value

        with trace.step("resolve") as out:
            resolved = resolve(intent, self.index, " ".join([*history, text])) if intent else None
            out.update(resolved=resolved.__dict__ if resolved else None)

        with trace.step("search") as out:
            hits, rtrace = self.retriever.retrieve(self.ses, " ".join([*history[-1:], text]), top=3)
            out.update(rtrace)

        with trace.step("templates") as out:
            rows = run_templates(self.ses, intent, resolved, today) if intent and resolved else []
            extra = list(dict.fromkeys(r["record_id"] for r in rows if not r["record_id"].startswith("std:")))
            out.update(rows=len(rows), extra_records=extra[:EXTRA_TEMPLATE_RECORDS])

        with trace.step("assemble") as out:
            a = assemble(
                self.ses,
                [h.record_id for h in hits],
                named=resolved.standard_ids if resolved else [],
                focus_grades=resolved.grade_ids if resolved else [],
                unmatched=resolved.unmatched_grades if resolved else [],
                today=today,
                scores={h.record_id: h.score for h in hits},
                extra_ids=extra[:EXTRA_TEMPLATE_RECORDS],
            )
            out.update(records=[r.id for r in a.records], context_chars=len(a.context), unmatched=a.unmatched)

        errors = None
        # D-81/D-82: Flash-Lite; one retry with the fact-check errors; if the verdict still fails, one try on Flash
        plan = [(PRIMARY, PRIMARY, ESCALATION), (PRIMARY,), (ESCALATION,)]
        for attempt, models in enumerate(plan, 1):
            with trace.step(f"answer_{attempt}", retry_errors=errors, models=models) as out:
                ares = generate(text, a.context, self.client, history, errors, models=models, today=today)
                out.update(attempts=ares.attempts, answer=ares.value.model_dump() if ares.value else None)
            if not ares.ok:
                if attempt < len(plan):
                    continue
                return Card("couldnt_confirm", COULDNT_CONFIRM)
            with trace.step(f"factcheck_{attempt}") as out:
                fc = fact_check(ares.value, a.records, text)
                out.update(kept=len(fc.kept), removed=fc.errors(), verdict_ok=fc.verdict.ok)
            if fc.verdict.ok:
                break
            errors = fc.errors()
        else:
            return Card("couldnt_confirm", COULDNT_CONFIRM)

        with trace.step("card") as out:
            titles = {r.id: r.title for r in a.records}
            cited = fc.cited_ids
            record_of = {i: r.id for r in a.records for i in [r.id] + [x for x in cited if f"[{x}]" in r.text]}
            why = [
                {"id": rid, "title": titles[rid]}
                for rid in dict.fromkeys(record_of[i] for i in cited if i in record_of)
            ]
            small = {
                r.id for r in a.records if r.type != "standard" and r.id in set(record_of.get(i, i) for i in cited)
            }
            graph = a.subgraph.prune(set(cited) | set(record_of.get(i, i) for i in cited), set(a.named), small)
            card = Card(
                "answered",
                verdict=fc.verdict.text,
                explanation=[c.text for c in fc.kept if c.section == "explanation"],
                what_to_do=[c.text for c in fc.kept if c.section == "what_to_do"],
                why_sure=why,
                not_in_data=list(ares.value.not_in_data) + [u for u in a.unmatched if u not in ares.value.not_in_data],
                removed_claims=len(fc.removed),
                graph=graph.to_dict(),
            )
            out.update(card={k: v for k, v in card.to_dict().items() if k != "graph"}, graph_nodes=len(graph.nodes))
        return card
