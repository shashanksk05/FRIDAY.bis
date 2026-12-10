"""Parts -> whole records (D-11): search small parts in Neo4j, score records, return records.

Record score = best part + 0.3 × mean of the next two best parts. Neo4j's cosine index returns (1 + cos) / 2;
it is converted back to cosine so scores mean the same everywhere (v2 mixed the two, D-08).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

PART_K = 60  # parts fetched per query before grouping
SECOND_WEIGHT = 0.3


@dataclass
class RecordHit:
    record_id: str
    record_type: str
    score: float
    parts: list[tuple[float, str, str]] = field(default_factory=list)  # (cosine, part id, kind)


def index_name(model_key: str) -> str:
    return f"part_emb_{model_key}"


def prop_name(model_key: str) -> str:
    return f"emb_{model_key}"


SCORINGS = ("best", "d11", "d11_fill")
DEFAULT_MODEL = "bge_base"  # D-70


def group(part_hits: list[tuple[str, str, str, str, float]], scoring: str = "best") -> list[RecordHit]:
    """(part id, kind, record id, record type, cosine) -> records ranked by a record score.

    d11       best + 0.3 × mean(next two)            (original D-11; favours records with many parts)
    best      best part only                         (default, D-69)
    d11_fill  like d11, but a record with fewer than 3 parts counts its best part in the missing places,
              so one-part records (provisions, QCO entries) are not penalised
    """
    by_record: dict[str, RecordHit] = {}
    for pid, kind, rid, rtype, cos in part_hits:
        hit = by_record.setdefault(rid, RecordHit(rid, rtype, 0.0))
        hit.parts.append((cos, pid, kind))
    for hit in by_record.values():
        hit.parts.sort(reverse=True)
        scores = [c for c, _, _ in hit.parts]
        if scoring == "best":
            hit.score = scores[0]
            continue
        rest = scores[1:3]
        if scoring == "d11_fill":
            rest = rest + [scores[0]] * (2 - len(rest))
        hit.score = scores[0] + (SECOND_WEIGHT * float(np.mean(rest)) if rest else 0.0)
    return sorted(by_record.values(), key=lambda h: h.score, reverse=True)


def search(
    session, model_key: str, query_vec: np.ndarray, top: int = 5, part_k: int = PART_K, scoring: str = "best"
) -> list[RecordHit]:
    return group(search_parts(session, model_key, query_vec, part_k), scoring)[:top]


def search_parts(session, model_key: str, query_vec: np.ndarray, part_k: int = PART_K) -> list[tuple]:
    rows = session.run(
        f"CALL db.index.vector.queryNodes('{index_name(model_key)}', $k, $v) YIELD node, score "
        "RETURN node.id AS id, node.kind AS kind, node.record_id AS rid, node.record_type AS rtype, score",
        k=part_k,
        v=[float(x) for x in query_vec],
    )
    return [(r["id"], r["kind"], r["rid"], r["rtype"], 2 * r["score"] - 1) for r in rows]
