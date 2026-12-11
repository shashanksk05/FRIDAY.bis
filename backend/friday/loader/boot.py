"""First-start loader for Docker (D-89): load the graph only if Neo4j is empty, then add the search vectors.

    python -m friday.loader.boot            # what the compose `loader` service runs, then exits
    python -m friday.loader.boot --force    # wipe and reload even if the graph has data

Steps, each printed so a failed start shows which one broke:
  1. wait for Neo4j     2. count nodes (skip everything if > 0, unless --force)
  3. build and validate the plan from data/ (read-only)     4. load     5. bge-base vectors + index (D-70)
  6. verify against the plan
Exit code 0 = graph ready; anything else stops the backend from starting (compose depends_on).
"""

from __future__ import annotations

import argparse
import sys
import time

EMBED_MODEL = "bge_base"


def log(step: str, msg: str) -> None:
    print(f"[loader] {step:8} {msg}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.loader.boot")
    parser.add_argument("--force", action="store_true", help="reload even if Neo4j already has data")
    args = parser.parse_args()

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings

    s = load_settings()
    driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
    for attempt in range(30):
        try:
            driver.verify_connectivity()
            break
        except Exception as e:
            log("wait", f"Neo4j not ready ({type(e).__name__}); retry {attempt + 1}/30")
            time.sleep(2)
    else:
        log("wait", "Neo4j never became reachable")
        return 1

    with driver:
        with driver.session() as ses:
            n = ses.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            vec = ses.run(
                f"SHOW INDEXES YIELD name WHERE name = 'part_emb_{EMBED_MODEL}' RETURN count(*) AS c"
            ).single()["c"]
        if n and vec and not args.force:
            log("check", f"graph already loaded ({n} nodes, vector index present); nothing to do")
            return 0

        from friday.loader.neo4j_load import LoadRefused, compare, load
        from friday.loader.plan import plan_from_disk

        if n == 0 or args.force:
            plan = plan_from_disk(with_clauses=True)
            if plan.errors:
                for e in plan.errors[:20]:
                    log("plan", f"ERROR {e}")
                return 1
            log("plan", f"{sum(plan.summary()[0].values())} nodes, {sum(plan.summary()[1].values())} relationships")
            try:
                db = load(plan, driver)
            except LoadRefused as e:
                log("load", str(e))
                return 1
            log("load", f"{sum(db['nodes'].values())} nodes, {sum(db['rels'].values())} relationships")
            diffs = compare(plan, db)
            for d in diffs:
                log("verify", f"DIFF {d}")
            if diffs:
                return 1
            log("verify", "graph matches the plan")
        else:
            log("check", f"graph has {n} nodes but no {EMBED_MODEL} vector index; adding vectors only")

        from friday.retrieval.embedders import MODELS, Embedder
        from friday.retrieval.store import embed_parts

        with driver.session() as ses:
            k = embed_parts(ses, Embedder(MODELS[EMBED_MODEL]))
        log("embed", f"{k} parts embedded and indexed ({EMBED_MODEL})")
    log("done", "graph ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
