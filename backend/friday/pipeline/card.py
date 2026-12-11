"""The verdict card (D-16) and its answer graph (D-76), built from the fact-checked answer only."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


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
    steps: list[str] = field(default_factory=list)  # reasoning lines (D-17)
    graph: dict = field(default_factory=dict)  # D-76 subgraph, pruned to cited + named nodes
    trace_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def build_card(assembly, answer, fc) -> Card:
    titles = {r.id: r.title for r in assembly.records}
    cited = fc.cited_ids
    record_of = {i: r.id for r in assembly.records for i in [r.id] + [x for x in cited if f"[{x}]" in r.text]}
    cited_records = {record_of.get(i, i) for i in cited}
    why = [{"id": rid, "title": titles[rid]} for rid in dict.fromkeys(record_of[i] for i in cited if i in record_of)]
    small = {r.id for r in assembly.records if r.type != "standard" and r.id in cited_records}
    graph = assembly.subgraph.prune(set(cited) | cited_records, set(assembly.named), small)
    return Card(
        "answered",
        verdict=fc.verdict.text,
        explanation=[c.text for c in fc.kept if c.section == "explanation"],
        what_to_do=[c.text for c in fc.kept if c.section == "what_to_do"],
        why_sure=why,
        not_in_data=list(answer.not_in_data) + [u for u in assembly.unmatched if u not in answer.not_in_data],
        removed_claims=len(fc.removed),
        graph=graph.to_dict(),
    )
