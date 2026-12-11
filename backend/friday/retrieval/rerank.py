"""Cross-encoder re-ranking of vector-search results (D-74).

Vector search (D-69/D-70) proposes the top records; a local cross-encoder reads the question together with each
record's best matching text and re-orders them. Runs on the CPU; models download from Hugging Face once.
"""

from __future__ import annotations

from dataclasses import dataclass

from friday.retrieval.search import RecordHit

RERANKERS = {
    "bge_reranker_base": "BAAI/bge-reranker-base",
    "minilm_l6": "cross-encoder/ms-marco-MiniLM-L-6-v2",
}
DEFAULT_RERANKER = "minilm_l6"  # D-75; None turns re-ranking off
CANDIDATES = 20  # records from vector search to re-rank
PARTS_PER_RECORD = 2  # best-matching parts joined as the record's text
MAX_CHARS = 1500


@dataclass
class Reranker:
    key: str
    _model: object = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(RERANKERS[self.key], device="cpu", max_length=512)
        return self._model

    def rerank(self, question: str, hits: list[RecordHit], texts: dict[str, str]) -> list[RecordHit]:
        """Re-order hits by cross-encoder score; each hit keeps its vector score in `parts` for the trace."""
        if not hits:
            return hits
        pairs = [(question, record_text(h, texts)) for h in hits]
        scores = self._load().predict(pairs, batch_size=16, show_progress_bar=False)
        for h, s in zip(hits, scores, strict=True):
            h.score = float(s)
        return sorted(hits, key=lambda h: h.score, reverse=True)


def record_text(hit: RecordHit, texts: dict[str, str]) -> str:
    best = [texts.get(pid, "") for _, pid, _ in hit.parts[:PARTS_PER_RECORD]]
    return " ".join(t for t in best if t)[:MAX_CHARS]


def part_texts(session, hits: list[RecordHit]) -> dict[str, str]:
    ids = [pid for h in hits for _, pid, _ in h.parts[:PARTS_PER_RECORD]]
    return {
        r["id"]: r["text"]
        for r in session.run("MATCH (p:Part) WHERE p.id IN $ids RETURN p.id AS id, p.text AS text", ids=ids)
    }
