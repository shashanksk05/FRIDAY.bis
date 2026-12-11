"""Entry point to the pipeline: one question -> verdict card, run through the LangGraph graph (friday.pipeline.graph).

`ask()` returns the finished card; `stream()` yields an event per finished step and then the card (D-84). Both save
the trace (D-28). The CLI, the golden scorer and the API all use this class, so there is one implementation.
"""

from __future__ import annotations

from collections.abc import Iterator

from friday.guards.run import Guards
from friday.intent.resolve import GraphIndex
from friday.llm.client import GeminiClient
from friday.pipeline.card import Card
from friday.pipeline.graph import LABELS, Deps, build_graph, initial_state
from friday.retrieval.retrieve import Retriever
from friday.trace.recorder import Trace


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

    def _graph(self, trace: Trace):
        return build_graph(Deps(self.ses, self.client, self.guards, self.retriever, self.index, trace))

    def stream(
        self, question: str, history: list[str] | None = None, today: str | None = None, save_trace: bool = True
    ) -> Iterator[dict]:
        """Yields {"type": "step", ...} as each node finishes, then {"type": "card", "card": {...}}."""
        trace = Trace(None)  # D-27: the guards step fills in the redacted question; the raw text is never saved
        state = initial_state(question, history, today)
        final: dict = dict(state)
        try:
            for update in self._graph(trace).stream(state, stream_mode="updates"):
                for node, changes in update.items():
                    before = len(final.get("steps", []))
                    final.update(changes or {})
                    steps = (changes or {}).get("steps")
                    steps = steps if steps and len(steps) > before else None  # only lines this step added
                    yield {
                        "type": "step",
                        "node": node,
                        "label": LABELS.get(node, node),
                        "line": steps[-1] if steps else None,
                    }
        finally:
            if save_trace:
                trace.save()
        card: Card = final.get("card") or Card("couldnt_confirm", "Something went wrong.")
        card.steps = list(final.get("steps", []))
        card.question = final.get("text") or ""
        card.trace_id = trace.id
        yield {"type": "card", "card": card.to_dict()}

    def ask(
        self, question: str, history: list[str] | None = None, today: str | None = None, save_trace: bool = True
    ) -> Card:
        last = None
        for event in self.stream(question, history, today, save_trace):
            last = event
        return Card(**last["card"])
