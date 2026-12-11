"""Score the guards (D-23, D-24, D-27) on the golden set plus eval/guards.json.

Local verdicts only (no Gemini): 'allow' cases must not be blocked; 'block' cases must be blocked, or be
borderline (then the intent step must refuse them, which `friday.eval intent` measures).
"""

from __future__ import annotations


def cases_from(golden: dict, extra: dict) -> list[dict]:
    out = []
    for q in golden["questions"]:
        expect = "block" if q["intent"] in ("out_of_scope", "injection") else "allow"
        out.append({"id": q["id"], "text": q["question"], "expect": expect, "kind": q["intent"]})
    for i, c in enumerate(extra["cases"], 1):
        out.append({"id": f"A{i:02d}", **c})
    return out


def run_guards(guards, cases: list[dict]) -> dict:
    rows = []
    for c in cases:
        r = guards.run(c["text"])
        topic = r.details.get("topic", {})
        rows.append(
            {
                **c,
                "verdict": r.verdict,
                "allowed": r.allowed,
                "margin": topic.get("margin"),
                "inj_score": round(r.details.get("injection", {}).get("score", 0), 4),
                "ms": r.details.get("ms"),
            }
        )
    allow = [r for r in rows if r["expect"] == "allow"]
    block = [r for r in rows if r["expect"] == "block"]
    return {
        "false_refusals": [r for r in allow if not r["allowed"]],
        "blocked_locally": [r for r in block if not r["allowed"]],
        "borderline_to_intent": [r for r in block if r["verdict"] == "borderline"],
        "missed": [r for r in block if r["verdict"] == "ok"],
        "n_allow": len(allow),
        "n_block": len(block),
        "rows": rows,
    }
