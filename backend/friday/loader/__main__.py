import argparse
import sys

from friday.loader.plan import plan_from_disk


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.loader", description="Validate and load the graph.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="validate everything and show what would be loaded (no database)")
    sub.add_parser("load", help="wipe Neo4j and load the plan (refused if the plan has errors)")
    sub.add_parser("verify", help="compare Neo4j with the plan")
    for p in sub.choices.values():
        p.add_argument("--no-clauses", action="store_true", help="skip clause parts (no data/extracted needed)")
    args = parser.parse_args()

    plan = plan_from_disk(with_clauses=not args.no_clauses)
    for e in plan.errors[:50]:
        print(f"ERROR {e}")
    if len(plan.errors) > 50:
        print(f"... and {len(plan.errors) - 50} more")
    nodes, rels = plan.summary()
    if args.cmd == "plan":
        print("Nodes:")
        for k, v in sorted(nodes.items()):
            print(f"  {k:16} {v:6}")
        print("Relationships:")
        for k, v in sorted(rels.items()):
            print(f"  {k:16} {v:6}")
        print(f"\n{sum(nodes.values())} nodes, {sum(rels.values())} relationships, {len(plan.errors)} errors")
        return 1 if plan.errors else 0

    from neo4j import GraphDatabase

    from friday.config.settings import ConfigError, load_settings
    from friday.loader.neo4j_load import LoadRefused, compare, counts, load

    try:
        settings = load_settings()
    except ConfigError as e:
        print(e, file=sys.stderr)
        return 1
    with GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)) as driver:
        try:
            db = load(plan, driver) if args.cmd == "load" else counts(driver)
        except LoadRefused as e:
            print(e, file=sys.stderr)
            return 1
    diffs = compare(plan, db)
    for d in diffs:
        print(f"DIFF {d}")
    print(
        f"{'loaded' if args.cmd == 'load' else 'checked'}: {sum(db['nodes'].values())} nodes, "
        f"{sum(db['rels'].values())} relationships; {len(diffs)} differences from the plan"
    )
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
