"""Completeness of assembled records on the golden set (D-11, D-21).

oracle      assemble the golden expected records: does the text contain every key fact? (tests the assembler)
end_to_end  assemble what search + re-rank returns (top 3): does it contain every key fact? (tests both)
A key fact counts as present when all its numbers appear (numbers) or most of its words do (wordy facts).
"""

from __future__ import annotations

from friday.eval.golden import numbers, words
from friday.preprocess.crosscheck import find_number
from friday.retrieval.assemble import assemble


def fact_present(fact: str, text: str) -> bool:
    nums = numbers(fact)
    if nums:
        return all(find_number(n, text) for n in nums)
    ws = words(fact)
    low = text.lower()
    return not ws or sum(w in low for w in ws) >= (len(ws) + 1) // 2


def check(ses, q: dict, record_ids: list[str], scores: dict | None = None) -> dict:
    a = assemble(ses, record_ids, scores=scores)
    ctx = a.context
    missing = [f for f in q["key_facts"] if not fact_present(f, ctx)]
    return {
        "id": q["id"],
        "records": [r.id for r in a.records],
        "missing": missing,
        "chars": len(ctx),
        "complete": not missing,
        "graph_nodes": len(a.subgraph.nodes),
    }


def summary(rows: list[dict]) -> dict:
    n = len(rows) or 1
    chars = sorted(r["chars"] for r in rows)
    return {
        "questions": len(rows),
        "complete_pct": round(100 * sum(r["complete"] for r in rows) / n, 1),
        "median_chars": chars[len(chars) // 2] if chars else 0,
        "max_chars": chars[-1] if chars else 0,
        "median_graph_nodes": sorted(r["graph_nodes"] for r in rows)[len(rows) // 2] if rows else 0,
    }
