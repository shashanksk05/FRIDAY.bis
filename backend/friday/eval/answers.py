"""End-to-end answers on the golden set (D-21): the final card, after the fact check.

In-scope questions: answered? key facts stated in the card? must-not answers absent? claims removed?
Guard questions: refused? Progress is saved after every question (resumable, quota-safe like the intent eval).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from friday.eval.assembly import fact_present
from friday.eval.intent import is_quota_error
from friday.preprocess.crosscheck import find_number


def card_text(card) -> str:
    return "\n".join([card.verdict, *card.explanation, *card.what_to_do, *card.not_in_data])


HISTORY = ("before", "earlier", "older", "previous", "previously", "used to", "was changed", "replaced", "until")


def must_not_hit(phrase: str, text: str) -> bool:
    """A must-not value counts only when stated as current: sentences that present it as history are ignored."""
    current = [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if not any(h in s.lower() for h in HISTORY)]
    return _hit(phrase, "\n".join(current))


def _hit(phrase: str, text: str) -> bool:
    nums = [n for n in phrase.replace(",", "").split() if n.replace(".", "").isdigit()]
    if nums:
        return all(find_number(n, text) for n in nums)
    return phrase.lower() in text.lower()


def run_answers(chain, questions: list[dict], progress: Path, today: str) -> list[dict]:
    done = {}
    if progress.exists():
        for line in progress.open():
            row = json.loads(line)
            if not row.get("quota"):
                done[row["id"]] = row
    progress.parent.mkdir(parents=True, exist_ok=True)
    with progress.open("a") as f:
        for q in questions:
            if q["id"] in done:
                continue
            t0 = time.perf_counter()
            card = chain.ask(q["question"], q.get("context"), today=today)
            from friday.trace.recorder import load_trace

            steps = load_trace(card.trace_id)["steps"]
            attempts = [a for s in steps for a in s["output"].get("attempts", [])]
            quota = card.status == "couldnt_confirm" and any(is_quota_error(a) for a in attempts)
            text = card_text(card)
            row = {
                "id": q["id"],
                "expect": "refuse" if q["intent"] in ("out_of_scope", "injection") else "answer",
                "status": card.status,
                "quota": quota,
                "trace": card.trace_id,
                "facts_missing": [k for k in q["key_facts"] if not fact_present(k, text)],
                "must_not_hits": [m for m in q["must_not"] if must_not_hit(m, text)],
                "removed": card.removed_claims,
                "seconds": round(time.perf_counter() - t0, 1),
                "verdict": card.verdict or card.message,
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            done[q["id"]] = row
            if quota:
                break
    return [done[q["id"]] for q in questions if q["id"] in done]


def summarise(rows: list[dict]) -> dict:
    ans = [r for r in rows if r["expect"] == "answer" and not r["quota"]]
    ref = [r for r in rows if r["expect"] == "refuse"]
    n = len(ans) or 1
    return {
        "scored": len(ans) + len(ref),
        "answered_pct": round(100 * sum(r["status"] == "answered" for r in ans) / n, 1),
        "facts_complete_pct": round(
            100 * sum(r["status"] == "answered" and not r["facts_missing"] for r in ans) / n, 1
        ),
        "must_not_violations": sum(len(r["must_not_hits"]) for r in rows),
        "claims_removed": sum(r["removed"] for r in rows),
        "refused_correctly": f"{sum(r['status'] == 'refused' for r in ref)}/{len(ref)}",
        "median_seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2] if rows else None,
    }
