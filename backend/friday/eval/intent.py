"""Score the intent step on the golden labels (D-21, D-71): intent and category accuracy per model."""

from __future__ import annotations

from collections import Counter

from friday.intent.classify import classify

GOLDEN_TO_CATEGORY = {"guard": "none"}


def run_intent(client, questions: list[dict], model: str) -> dict:
    rows, attempts = [], Counter()
    for q in questions:
        res = classify(q["question"], client, q.get("context"), models=(model,))
        attempts[res.attempts[-1]["status"]] += 1
        got = res.value
        want_cat = GOLDEN_TO_CATEGORY.get(q["category"], q["category"])
        rows.append(
            {
                "id": q["id"],
                "want_intent": q["intent"],
                "got_intent": got.intent if got else None,
                "want_category": want_cat,
                "got_category": got.category if got else None,
                "valid": got is not None,
                "ms": res.attempts[-1]["ms"],
            }
        )
    n = len(rows)
    return {
        "model": model,
        "valid_json": round(100 * sum(r["valid"] for r in rows) / n, 1),
        "intent_acc": round(100 * sum(r["want_intent"] == r["got_intent"] for r in rows) / n, 1),
        "category_acc": round(100 * sum(r["want_category"] == r["got_category"] for r in rows) / n, 1),
        "median_ms": sorted(r["ms"] for r in rows)[n // 2],
        "rows": rows,
    }
