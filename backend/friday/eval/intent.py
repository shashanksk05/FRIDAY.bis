"""Score the intent step on the golden labels (D-21, D-71): intent and category accuracy per model.

Progress is saved after every question to eval/results/intent-progress-<model>.jsonl, so a run stopped by the
free-tier quota keeps its work and resumes where it left off. Quota errors are counted separately from wrong
answers: a question the API refused says nothing about the model.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from friday.intent.classify import classify

GOLDEN_TO_CATEGORY = {"guard": "none"}


def is_quota_error(attempt: dict) -> bool:
    err = attempt.get("error", "")
    return "429" in err or "RESOURCE_EXHAUSTED" in err or "rate limited" in err


def sample(questions: list[dict], n: int | None, seed: int = 7) -> list[dict]:
    """A fixed, reproducible sample of n questions, kept in golden order."""
    if not n or n >= len(questions):
        return questions
    picked = {q["id"] for q in random.Random(seed).sample(questions, n)}
    return [q for q in questions if q["id"] in picked]


def run_intent(client, questions: list[dict], model: str, progress: Path) -> dict:
    done = {}
    if progress.exists():
        for line in progress.open():
            row = json.loads(line)
            if not row.get("quota"):  # quota failures are retried on the next run
                done[row["id"]] = row
    progress.parent.mkdir(parents=True, exist_ok=True)
    with progress.open("a") as f:
        for q in questions:
            if q["id"] in done:
                continue
            res = classify(q["question"], client, q.get("context"), models=(model,))
            last = res.attempts[-1]
            got = res.value
            row = {
                "id": q["id"],
                "want_intent": q["intent"],
                "got_intent": got.intent if got else None,
                "want_category": GOLDEN_TO_CATEGORY.get(q["category"], q["category"]),
                "got_category": got.category if got else None,
                "valid": got is not None,
                "quota": (not got) and is_quota_error(last),
                "ms": last["ms"],
            }
            f.write(json.dumps(row) + "\n")
            f.flush()
            done[q["id"]] = row
            if row["quota"]:
                break  # the quota is gone: stop instead of waiting through every remaining question
    rows = [done[q["id"]] for q in questions if q["id"] in done]
    scored = [r for r in rows if not r["quota"]]
    n = len(scored) or 1
    return {
        "model": model,
        "scored": len(scored),
        "pending": len(questions) - len(scored),
        "valid_json": round(100 * sum(r["valid"] for r in scored) / n, 1),
        "intent_acc": round(100 * sum(r["want_intent"] == r["got_intent"] for r in scored) / n, 1),
        "category_acc": round(100 * sum(r["want_category"] == r["got_category"] for r in scored) / n, 1),
        "median_ms": sorted(r["ms"] for r in scored)[len(scored) // 2] if scored else None,
        "rows": rows,
    }
