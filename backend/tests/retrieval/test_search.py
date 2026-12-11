from friday.eval.retrieval import ModelResult, QuestionResult, pick_winner, score_question
from friday.retrieval.search import group


def test_group_scores_best_plus_next_two():
    hits = [
        ("p1", "requirement", "A", "standard", 0.9),
        ("p2", "clause", "A", "standard", 0.5),
        ("p3", "clause", "A", "standard", 0.3),
        ("p4", "summary", "B", "standard", 0.95),
    ]
    ranked = group(hits, scoring="d11")
    assert ranked[0].record_id == "A"  # 0.9 + 0.3 * mean(0.5, 0.3) = 1.02 beats B's single 0.95
    assert round(ranked[0].score, 3) == 1.02 and round(ranked[1].score, 3) == 0.95
    assert group(hits)[0].record_id == "B"  # default (D-69): best part only, the exact single match wins
    filled = group(hits, scoring="d11_fill")
    assert filled[0].record_id == "B" and round(filled[0].score, 3) == round(0.95 * 1.3, 3)


def test_score_question_all_and_any():
    q = {"id": "G", "expect_records": ["X", "Y"], "match": "all"}
    assert score_question(q, ["X", "Z", "Y"]).hit3 and not score_question(q, ["X", "Z", "W", "Y"]).hit3
    q_any = dict(q, match="any")
    r = score_question(q_any, ["Z", "Y"])
    assert r.hit3 and not r.hit1 and r.rr == 0.5


def _res(model, hit1):
    return ModelResult(model, [QuestionResult("G", [], h, h, float(h)) for h in hit1])


def test_pick_winner_prefers_local_within_margin():
    local = {"bge"}
    api_slightly_better = [_res("gemini", [1] * 51 + [0] * 49), _res("bge", [1] * 50 + [0] * 50)]
    assert pick_winner(api_slightly_better, local) == "bge"
    api_much_better = [_res("gemini", [1] * 60 + [0] * 40), _res("bge", [1] * 50 + [0] * 50)]
    assert pick_winner(api_much_better, local) == "gemini"


def test_defaults_follow_d69_d70():
    import inspect

    from friday.retrieval.search import DEFAULT_MODEL, search

    assert inspect.signature(search).parameters["scoring"].default == "best"
    assert inspect.signature(group).parameters["scoring"].default == "best"
    assert DEFAULT_MODEL == "bge_base"


def test_reranker_reorders_by_cross_encoder_score():
    from types import SimpleNamespace

    from friday.retrieval.rerank import Reranker
    from friday.retrieval.search import RecordHit

    hits = [
        RecordHit("A", "standard", 0.9, [(0.9, "pA", "clause")]),
        RecordHit("B", "provision", 0.8, [(0.8, "pB", "provision")]),
    ]
    rr = Reranker(
        "minilm_l6", SimpleNamespace(predict=lambda pairs, **kw: [0.1 if "about A" in t else 2.0 for _, t in pairs])
    )
    ranked = rr.rerank("q", hits, {"pA": "about A", "pB": "about B"})
    assert [h.record_id for h in ranked] == ["B", "A"] and ranked[0].score == 2.0
