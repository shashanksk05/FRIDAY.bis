"""The retrieval entry point for the pipeline: vector search (D-69/D-70), then re-rank (D-74/D-75).

Returns the ranked records plus a trace dict (D-28): vector order, re-ranked order, timings.
"""

from __future__ import annotations

import time

from friday.retrieval.embedders import MODELS, Embedder
from friday.retrieval.rerank import CANDIDATES, DEFAULT_RERANKER, Reranker, part_texts
from friday.retrieval.search import DEFAULT_MODEL, RecordHit, group, search_parts


class Retriever:
    def __init__(self, model_key: str = DEFAULT_MODEL, reranker: str | None = DEFAULT_RERANKER):
        self.embedder = Embedder(MODELS[model_key])
        self.model_key = model_key
        self.reranker = Reranker(reranker) if reranker else None

    def retrieve(self, session, question: str, top: int = 5) -> tuple[list[RecordHit], dict]:
        t0 = time.perf_counter()
        hits = group(search_parts(session, self.model_key, self.embedder.query(question)), "best")[:CANDIDATES]
        trace = {
            "model": self.model_key,
            "vector_order": [(h.record_id, round(h.score, 4)) for h in hits[:10]],
            "vector_ms": round((time.perf_counter() - t0) * 1000, 1),
            "reranker": None,
        }
        if self.reranker:
            t1 = time.perf_counter()
            hits = self.reranker.rerank(question, hits, part_texts(session, hits))
            trace.update(
                reranker=self.reranker.key,
                reranked_order=[(h.record_id, round(h.score, 3)) for h in hits[:10]],
                rerank_ms=round((time.perf_counter() - t1) * 1000, 1),
            )
        return hits[:top], trace
