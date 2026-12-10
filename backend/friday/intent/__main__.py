import argparse
import datetime as dt
import json
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.intent", description="Question -> intent -> Cypher rows.")
    parser.add_argument("question")
    parser.add_argument("--history", action="append", default=[], help="an earlier question (repeatable)")
    parser.add_argument("--no-graph", action="store_true", help="stop after the intent JSON")
    args = parser.parse_args()

    from friday.intent.classify import classify
    from friday.llm.client import GeminiClient

    res = classify(args.question, GeminiClient(), args.history)
    for a in res.attempts:
        print(f"attempt {a['model']:24} {a['status']:5} {a['ms']:>8} ms  {a.get('error', '')}")
    if not res.ok:
        print("no valid intent: the answer step must show the safe 'couldn't confirm' card (D-25)")
        return 1
    intent = res.value
    print(json.dumps(intent.model_dump(), indent=2))
    if args.no_graph:
        return 0

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings
    from friday.intent.resolve import GraphIndex, resolve
    from friday.intent.templates import run_templates

    s = load_settings()
    with GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password)) as d, d.session() as ses:
        resolved = resolve(intent, GraphIndex.from_neo4j(ses))
        print(
            f"\nresolved standards {resolved.standard_ids} grades {resolved.grade_ids} "
            f"unmatched {resolved.unmatched_grades}"
        )
        rows = run_templates(ses, intent, resolved, dt.date.today().isoformat())
    print(f"{len(rows)} rows from templates")
    for r in rows[:15]:
        d = r["data"]
        label = d.get("metric_label") or d.get("plain_rule") or d.get("product") or d.get("title") or ""
        extra = " ".join(str(d[k]) for k in ("limit_type", "value", "unit", "condition", "deferred_until") if d.get(k))
        print(f"  [{r['template']}] {r['row_id']}: {label[:70]} {extra[:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
