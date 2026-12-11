import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.pipeline", description="Ask FRIDAY one question.")
    parser.add_argument("question")
    parser.add_argument("--history", action="append", default=[], help="an earlier question (repeatable)")
    parser.add_argument("--graph", action="store_true", help="also print the answer graph")
    args = parser.parse_args()

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings
    from friday.pipeline.chain import Chain

    s = load_settings()
    with GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password)) as d, d.session() as ses:
        card = Chain(ses).ask(args.question, args.history)
    print(f"[{card.status}] trace {card.trace_id}")
    if card.steps:
        print("HOW FRIDAY FOUND THIS:")
        for i, line in enumerate(card.steps, 1):
            print(f"  {i}. {line}")
    if card.message:
        print(card.message)
        return 0
    print(f"\nVERDICT: {card.verdict}")
    for line in card.explanation:
        print(f"  • {line}")
    if card.what_to_do:
        print("WHAT TO DO:")
        for line in card.what_to_do:
            print(f"  → {line}")
    if card.not_in_data:
        print(f"NOT IN THE DATA: {', '.join(card.not_in_data)}")
    print("WHY WE'RE SURE: " + "; ".join(w["title"] for w in card.why_sure))
    print(f"(claims removed by the fact check: {card.removed_claims}; graph: {len(card.graph.get('nodes', []))} nodes)")
    if args.graph:
        for n in card.graph.get("nodes", []):
            print(f"  node {n['id']}: {n['title']} — {'; '.join(n['why'])}")
        for e in card.graph.get("edges", []):
            print(f"  edge {e['from']} -{e['rel']}-> {e['to']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
