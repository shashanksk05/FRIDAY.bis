"""The verdict card (D-16) and its answer graph (D-76), built from the fact-checked answer only."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Card:
    status: str  # answered | couldnt_confirm | refused
    message: str = ""
    question: str = ""  # the redacted question (D-27): what FRIDAY actually answered
    verdict: str = ""
    explanation: list[str] = field(default_factory=list)
    what_to_do: list[str] = field(default_factory=list)
    claims: list[dict] = field(default_factory=list)  # every kept claim: {section, text, node_ids} (D-26)
    why_sure: list[dict] = field(default_factory=list)  # records the kept claims cite (D-16 "Why we're sure")
    not_in_data: list[str] = field(default_factory=list)
    removed_claims: int = 0
    steps: list[str] = field(default_factory=list)  # reasoning lines (D-17)
    graph: dict = field(default_factory=lambda: {"nodes": [], "edges": []})  # D-76 subgraph: cited + named nodes
    trace_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def build_card(assembly, answer, fc) -> Card:
    titles = {r.id: r.title for r in assembly.records}
    cited = fc.cited_ids
    record_of: dict[str, str] = {r.id: r.id for r in assembly.records}
    for r in assembly.records:  # a line shown in several records belongs to the first (best-ranked) one
        for x in cited:
            if f"[{x}]" in r.text:
                record_of.setdefault(x, r.id)
    cited_records = {record_of.get(i, i) for i in cited}
    small = {r.id for r in assembly.records if r.type != "standard" and r.id in cited_records}
    graph = assembly.subgraph.prune(set(cited) | cited_records, set(assembly.named), small)
    nodes = assembly.subgraph.nodes
    why = [
        {"id": rid, "title": titles[rid], "source": nodes.get(rid, {}).get("source", {})}
        for rid in dict.fromkeys(record_of[i] for i in cited if i in record_of)
    ]
    return Card(
        "answered",
        verdict=fc.verdict.text,
        explanation=[c.text for c in fc.kept if c.section == "explanation"],
        what_to_do=[c.text for c in fc.kept if c.section == "what_to_do"],
        claims=[{"section": c.section, "text": c.text, "node_ids": list(c.node_ids)} for c in fc.kept],
        why_sure=why,
        not_in_data=list(answer.not_in_data) + [u for u in assembly.unmatched if u not in answer.not_in_data],
        removed_claims=len(fc.removed),
        graph=graph.to_dict(),
    )
