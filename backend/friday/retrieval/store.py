"""Write part vectors to Neo4j and create one cosine vector index per model (D-67).

Run after every `friday.loader load` (the load wipes the graph); vectors come from the embedding cache, so this
is fast after the first run.
"""

from __future__ import annotations

from friday.retrieval.embedders import Embedder
from friday.retrieval.search import index_name, prop_name

BATCH = 200


def embed_parts(session, embedder: Embedder) -> int:
    rows = [(r["id"], r["text"]) for r in session.run("MATCH (p:Part) RETURN p.id AS id, p.text AS text ORDER BY id")]
    if not rows:
        raise RuntimeError("no Part nodes: run `python -m friday.loader load` first")
    vecs = embedder.passages([t for _, t in rows])
    spec, prop = embedder.spec, prop_name(embedder.spec.key)
    session.run(f"DROP INDEX {index_name(spec.key)} IF EXISTS").consume()
    for i in range(0, len(rows), BATCH):
        batch = [
            {"id": pid, "v": [float(x) for x in vec]}
            for (pid, _), vec in zip(rows[i : i + BATCH], vecs[i : i + BATCH], strict=True)
        ]
        session.run(f"UNWIND $rows AS r MATCH (p:Part {{id: r.id}}) SET p.{prop} = r.v", rows=batch).consume()
    session.run(
        f"CREATE VECTOR INDEX {index_name(spec.key)} IF NOT EXISTS FOR (p:Part) ON (p.{prop}) "
        f"OPTIONS {{indexConfig: {{`vector.dimensions`: {spec.dim}, `vector.similarity_function`: 'cosine'}}}}"
    ).consume()
    session.run("CALL db.awaitIndexes(300)").consume()
    return len(rows)
