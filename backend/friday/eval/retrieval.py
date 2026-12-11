"""Score search on the golden set (D-21, D-67): hit@1, hit@3 and MRR per embedding model.

hit@1  the top record is one of the expected records.
hit@3  'any': some expected record is in the top 3; 'all': every expected record is in the top max(3, n expected).
MRR    mean of 1 / rank of the first expected record (0 if not in the top 10).
Follow-up questions are searched with their context prepended (D-19).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from friday.retrieval.embedders import Embedder
from friday.retrieval.search import group, search_parts

TOP = 10


@dataclass
class QuestionResult:
    id: str
    ranked: list[str]
    hit1: bool
    hit3: bool
    rr: float


@dataclass
class ModelResult:
    model: str
    results: list[QuestionResult] = field(default_factory=list)
    seconds_per_query: float = 0.0

    def metric(self, name: str) -> float:
        vals = [getattr(r, name) for r in self.results]
        return round(100 * sum(vals) / len(vals), 1) if vals else 0.0


def score_question(q: dict, ranked: list[str]) -> QuestionResult:
    expected = q["expect_records"]
    hit1 = bool(ranked) and ranked[0] in expected
    if q["match"] == "any":
        hit3 = any(r in expected for r in ranked[:3])
    else:
        hit3 = all(r in ranked[: max(3, len(expected))] for r in expected)
    first = next((i for i, r in enumerate(ranked, 1) if r in expected), None)
    return QuestionResult(q["id"], ranked, hit1, hit3, 1 / first if first else 0.0)


def query_text(q: dict) -> str:
    return " ".join([*q.get("context", []), q["question"]])


def run_model(
    session, model_key: str, embedder: Embedder, questions: list[dict], scorings: tuple[str, ...] = ("best",)
) -> list[ModelResult]:
    """One search per question; every record-scoring formula is applied to the same part hits."""
    out = {sc: ModelResult(model_key if len(scorings) == 1 else f"{model_key}/{sc}") for sc in scorings}
    t0 = time.perf_counter()
    for q in questions:
        parts = search_parts(session, model_key, embedder.query(query_text(q)))
        for sc in scorings:
            out[sc].results.append(score_question(q, [h.record_id for h in group(parts, sc)[:TOP]]))
    per_q = round((time.perf_counter() - t0) / max(1, len(questions)), 3)
    for r in out.values():
        r.seconds_per_query = per_q
    return list(out.values())


def pick_winner(results: list[ModelResult], local: set[str], margin: float = 2.0) -> str:
    """D-68: best hit@1 (then hit@3, MRR); a local model wins unless an API model is ahead by more than margin."""
    ranked = sorted(results, key=lambda r: (r.metric("hit1"), r.metric("hit3"), r.metric("rr")), reverse=True)
    best = ranked[0]
    if best.model in local:
        return best.model
    best_local = next((r for r in ranked if r.model in local), None)
    if best_local and best.metric("hit1") - best_local.metric("hit1") <= margin:
        return best_local.model
    return best.model


def run_rerank(session, model_key: str, embedder: Embedder, questions: list[dict], rerankers: list[str]) -> list:
    """Vector search (best-part scoring) once per question; then each re-ranker re-orders the same candidates.
    Returns ModelResults named '<model>' (no re-rank) and '<model>+<reranker>'."""
    from friday.retrieval.rerank import CANDIDATES, Reranker, part_texts

    names = [model_key] + [f"{model_key}+{r}" for r in rerankers]
    out = {n: ModelResult(n) for n in names}
    models = {r: Reranker(r) for r in rerankers}
    timing = {n: 0.0 for n in names}
    for q in questions:
        text = query_text(q)
        t0 = time.perf_counter()
        hits = group(search_parts(session, model_key, embedder.query(text)), "best")[:CANDIDATES]
        timing[model_key] += time.perf_counter() - t0
        out[model_key].results.append(score_question(q, [h.record_id for h in hits[:TOP]]))
        texts = part_texts(session, hits)
        for r, rr in models.items():
            t1 = time.perf_counter()
            ranked = rr.rerank(text, [type(h)(h.record_id, h.record_type, h.score, list(h.parts)) for h in hits], texts)
            timing[f"{model_key}+{r}"] += time.perf_counter() - t1
            out[f"{model_key}+{r}"].results.append(score_question(q, [h.record_id for h in ranked[:TOP]]))
    for n in names:
        out[n].seconds_per_query = round(timing[n] / max(1, len(questions)), 3)
    return list(out.values())
