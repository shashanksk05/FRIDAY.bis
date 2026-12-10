"""Dataset step 8, part 2: write a Plan to Neo4j (D-07: validate first, then wipe and reload).

Nothing is written if the plan has errors. The reload is a full wipe, so the graph always matches the CSVs
exactly (v2 kept stale data). Vectors are added later, once the embedding model is chosen (O-8).
"""

from __future__ import annotations

from collections import Counter, defaultdict

from friday.loader.plan import Plan

BATCH = 500


class LoadRefused(RuntimeError):
    pass


def _batches(rows: list, size: int = BATCH):
    for i in range(0, len(rows), size):
        yield rows[i : i + size]


def load(plan: Plan, driver, database: str = "neo4j") -> dict:
    if plan.errors:
        raise LoadRefused(f"plan has {len(plan.errors)} errors; nothing written")
    with driver.session(database=database) as s:
        s.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 1000 ROWS").consume()
        for label in plan.nodes:
            s.run(f"CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE")
        for label, rows in plan.nodes.items():
            for batch in _batches(rows):
                s.run(f"UNWIND $rows AS r CREATE (n:{label}) SET n = r", rows=batch).consume()
        grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
        for rel, a, b, props in plan.rels:
            grouped[(rel, plan.label_of[a], plan.label_of[b])].append({"a": a, "b": b, "p": props})
        for (rel, la, lb), rows in grouped.items():
            for batch in _batches(rows):
                s.run(
                    f"UNWIND $rows AS r MATCH (a:{la} {{id: r.a}}) MATCH (b:{lb} {{id: r.b}}) "
                    f"CREATE (a)-[x:{rel}]->(b) SET x = r.p",
                    rows=batch,
                ).consume()
    return counts(driver, database)


def counts(driver, database: str = "neo4j") -> dict:
    with driver.session(database=database) as s:
        nodes = {r["label"]: r["n"] for r in s.run("MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n")}
        rels = {r["t"]: r["n"] for r in s.run("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n")}
    return {"nodes": nodes, "rels": rels}


def compare(plan: Plan, db: dict) -> list[str]:
    """Differences between what the plan says and what Neo4j holds; empty means the load is exact."""
    want_nodes, want_rels = plan.summary()
    diffs = []
    for kind, want, have in (("nodes", want_nodes, Counter(db["nodes"])), ("rels", want_rels, Counter(db["rels"]))):
        for k in sorted(set(want) | set(have)):
            if want[k] != have[k]:
                diffs.append(f"{kind} {k}: plan {want[k]}, database {have[k]}")
    return diffs
