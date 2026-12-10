"""Two interchangeable stores with the same interface:
  - Neo4jStore: vector index + knowledge graph in Neo4j (the real thing)
  - LocalStore: in-memory numpy fallback so the demo still runs if wifi/Aura dies
"""
import hashlib
import json

import numpy as np

VECTOR_INDEX = "chunk_embedding"
SCALAR_KEYS = ["id", "number", "title", "year", "summary", "domain", "kind", "product", "status", "amendments",
               "supersedes", "scheme", "qco", "qco_status", "licence", "marking", "sale_rule", "source_title",
               "source_url", "source_type", "last_verified", "type", "issued_by", "reference", "date",
               "effective"]
REG_RELS = "GOVERNED_BY|CERTIFIED_UNDER|LEGAL_BASIS|ISSUED_UNDER"


class Neo4jStore:
    name = "Neo4j"

    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j"):
        from neo4j import GraphDatabase

        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.driver.verify_connectivity()
        self.database = database

    def _run(self, query: str, **params) -> list[dict]:
        records, _, _ = self.driver.execute_query(query, params, database_=self.database)
        return [r.data() for r in records]

    # ---------- ingestion ----------
    def ingest(self, standards, chunks, embeddings, dim: int, reset: bool = False, fingerprint: str = ""):
        if reset:
            self._run(
                "MATCH (n) WHERE n:Standard OR n:Regulation OR n:Chunk OR n:Parameter OR n:TestMethod OR n:Product "
                "OR n:FridayMeta DETACH DELETE n"
            )
        for label, key in [("Standard", "id"), ("Regulation", "id"), ("Chunk", "id"), ("Parameter", "id"),
                           ("TestMethod", "id"), ("Product", "name")]:
            self._run(
                f"CREATE CONSTRAINT {label.lower()}_{key} IF NOT EXISTS "
                f"FOR (n:{label}) REQUIRE n.{key} IS UNIQUE"
            )
        self._run(
            f"CREATE VECTOR INDEX {VECTOR_INDEX} IF NOT EXISTS FOR (c:Chunk) ON (c.embedding) "
            f"OPTIONS {{indexConfig: {{`vector.dimensions`: {int(dim)}, "
            f"`vector.similarity_function`: 'cosine'}}}}"
        )

        stds = [s for s in standards if s.get("kind", "standard") == "standard"]
        regs = [s for s in standards if s.get("kind") == "regulation"]
        std_keys = ("id", "number", "title", "year", "summary", "domain", "product", "status", "amendments",
                    "supersedes", "scheme", "qco", "qco_status", "licence", "marking", "sale_rule",
                    "source_title", "source_url", "source_type", "last_verified")
        self._run(
            "UNWIND $rows AS row MERGE (s:Standard {id: row.id}) SET s += row, s.stub=false",
            rows=[{k: (s.get(k) if s.get(k) is not None else "") for k in std_keys} for s in stds],
        )
        reg_keys = ("id", "title", "summary", "domain", "type", "issued_by", "reference", "date", "effective",
                    "status", "source_title", "source_url", "source_type", "last_verified")
        self._run(
            "UNWIND $rows AS row MERGE (g:Regulation {id: row.id}) SET g += row, g.name=row.title",
            rows=[{**{k: (r.get(k) or "") for k in reg_keys}, "facts_json": json.dumps(r.get("facts", []))}
                  for r in regs],
        )
        # links from standards / regulations to regulations: one fixed relationship type per query
        for rel in ("GOVERNED_BY", "CERTIFIED_UNDER", "LEGAL_BASIS", "ISSUED_UNDER"):
            self._run(
                f"UNWIND $rows AS row MATCH (s) WHERE s.id = row.src AND (s:Standard OR s:Regulation) "
                f"MATCH (g:Regulation {{id: row.dst}}) MERGE (s)-[:{rel}]->(g)",
                rows=[{"src": s["id"], "dst": r["id"]} for s in standards for r in s.get("regs", [])
                      if r["rel"] == rel],
            )
        self._run(
            "UNWIND $rows AS row MATCH (s:Standard {id: row.std}) "
            "MERGE (p:Product {name: row.name}) MERGE (s)-[:APPLIES_TO]->(p)",
            rows=[{"std": s["id"], "name": n} for s in stds for n in s["products"]],
        )
        self._run(
            "UNWIND $rows AS row MATCH (s:Standard {id: row.std}) "
            "MERGE (p:Parameter {id: row.p.id}) SET p += row.p MERGE (s)-[:SPECIFIES]->(p)",
            rows=[{"std": s["id"], "p": p} for s in standards for p in s["params"]],
        )
        self._run(
            "UNWIND $rows AS row MATCH (s) WHERE s.id = row.std AND (s:Standard OR s:Regulation) "
            "MERGE (t:TestMethod {id: row.id}) SET t.name=row.name MERGE (s)-[:TESTED_BY]->(t)",
            rows=[{"std": s["id"], **t} for s in standards for t in s["tests"]],
        )
        self._run(
            "UNWIND $rows AS row MATCH (s:Standard {id: row.std}) "
            "MERGE (o:Standard {id: row.id}) ON CREATE SET o.stub=true, o.title=row.title "
            "MERGE (s)-[:REFERS_TO]->(o)",
            rows=[{"std": s["id"], **r} for s in standards for r in s["refs"]],
        )
        self._run(
            "UNWIND $rows AS row MATCH (s) WHERE s.id = row.std AND (s:Standard OR s:Regulation) "
            "MERGE (c:Chunk {id: row.id}) "
            "SET c.text=row.text, c.section=row.section, c.standard_id=row.std, c.domain=row.domain, "
            "c.embedding=row.embedding "
            "MERGE (s)-[:HAS_CHUNK]->(c)",
            rows=[
                {"id": c["id"], "std": c["standard_id"], "text": c["text"],
                 "section": c["section"], "domain": c["domain"], "embedding": e}
                for c, e in zip(chunks, embeddings)
            ],
        )

        self._run(
            "UNWIND $rows AS row MATCH (g:Regulation {id: row.src}) MATCH (s) WHERE s.id = row.dst "
            "AND (s:Standard OR s:Regulation) MERGE (g)-[:COVERS]->(s)",
            rows=[{"src": r["id"], "dst": d} for r in regs for d in r.get("covers", [])],
        )
        if fingerprint:  # written last, so a half-finished load never looks up to date
            self._run("MERGE (m:FridayMeta {id: 'dataset'}) SET m.fingerprint = $fp", fp=fingerprint)

    def add_records(self, records, chunks, embeddings, dim: int, fingerprint: str):
        """Add uploaded records to the live graph (MERGE-based, nothing else is touched)."""
        self.ingest(records, chunks, embeddings, dim, reset=False, fingerprint=fingerprint)

    def remove_record(self, record_id: str, fingerprint: str):
        self._run("MATCH (s:Standard {id: $id}) OPTIONAL MATCH (s)-[:HAS_CHUNK]->(c:Chunk) "
                  "OPTIONAL MATCH (s)-[:SPECIFIES]->(p:Parameter) DETACH DELETE c, p, s", id=record_id)
        self._run("MERGE (m:FridayMeta {id: 'dataset'}) SET m.fingerprint = $fp", fp=fingerprint)

    def summary(self) -> dict:
        """Node / relationship counts for the ingest report."""
        nodes = {r["label"]: r["n"] for r in self._run(
            "MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n ORDER BY n DESC")}
        rels = {r["rel"]: r["n"] for r in self._run(
            "MATCH ()-[r]->() RETURN type(r) AS rel, count(*) AS n ORDER BY n DESC")}
        return {"nodes": nodes, "relationships": rels}

    def is_ready(self, fingerprint: str) -> bool:
        """True only if the graph was loaded from exactly the current dataset and embedding model.
        Comparing record counts was not enough: editing a record's text kept the counts the same, so a
        database loaded earlier (a Docker volume or AuraDB) kept serving the old text."""
        try:
            rows = self._run("MATCH (m:FridayMeta {id: 'dataset'}) RETURN m.fingerprint AS fp")
            return bool(rows) and rows[0]["fp"] == fingerprint
        except Exception:
            return False

    # ---------- retrieval ----------
    def vector_search(self, emb: list[float], k: int, domain: str | None = None) -> list[dict]:
        fetch = max(k * 8, 40) if domain else k
        return self._run(
            f"CALL db.index.vector.queryNodes('{VECTOR_INDEX}', $fetch, $emb) YIELD node, score "
            "WHERE $domain IS NULL OR node.domain = $domain "
            "RETURN node.id AS id, node.text AS text, node.section AS section, "
            "node.standard_id AS standard_id, node.domain AS domain, score "
            "ORDER BY score DESC LIMIT $k",
            fetch=fetch, emb=emb, domain=domain, k=k,
        )

    def chunks_for_standard(self, std_id: str, n: int = 4) -> list[dict]:
        return self._run(
            "MATCH (s {id: $id})-[:HAS_CHUNK]->(c:Chunk) "
            "RETURN c.id AS id, c.text AS text, c.section AS section, "
            "c.standard_id AS standard_id, c.domain AS domain, 1.0 AS score ORDER BY c.id LIMIT $n",
            id=std_id, n=n,
        )

    def find_standards(self, numbers: list[str], domain: str | None = None) -> list[str]:
        if not numbers:
            return []
        rows = self._run(
            "MATCH (s:Standard) WHERE s.number IN $numbers AND coalesce(s.stub, false) = false "
            "AND ($domain IS NULL OR s.domain = $domain) RETURN s.id AS id",
            numbers=numbers, domain=domain,
        )
        return [r["id"] for r in rows]

    def expand(self, std_ids: list[str]) -> list[dict]:
        """Graph expansion: from retrieved nodes to their parameters, tests, references, products,
        governing orders / schemes / laws, and (for regulations) the standards they cover."""
        rows = self._run(
            "MATCH (s) WHERE s.id IN $ids AND (s:Standard OR s:Regulation) "
            "RETURN s{.*, labels: labels(s)} AS std, "
            "[(s)-[:SPECIFIES]->(p:Parameter) | p{.*}] AS params, "
            "[(s)-[:TESTED_BY]->(t:TestMethod) | t{.*}] AS tests, "
            "[(s)-[:REFERS_TO]->(o:Standard) | o{.id, .title}] AS refs, "
            "[(s)-[:APPLIES_TO]->(pr:Product) | pr.name] AS products, "
            f"[(s)-[r:{REG_RELS}]->(g:Regulation) | g{{.id, .name, .type, .summary, rel: type(r)}}] AS regs, "
            "[(s)-[:COVERS]->(x) | x{.id, .title}][..12] AS covers",
            ids=std_ids,
        )
        for r in rows:
            r["std"].pop("embedding", None)
            labels = r["std"].pop("labels", [])
            r["std"]["kind"] = "regulation" if "Regulation" in labels else "standard"
            if r["std"]["kind"] == "regulation":
                r["products"] = [r["std"].get("type", "")]
                facts = r["std"].pop("facts_json", "[]")
                r["facts"] = json.loads(facts or "[]")
            else:
                r["facts"] = []
        order = {sid: i for i, sid in enumerate(std_ids)}
        return sorted(rows, key=lambda r: order.get(r["std"]["id"], 99))


class LocalStore:
    name = "Local (in-memory fallback)"

    def __init__(self, standards, chunks, embeddings):
        self.standards = {s["id"]: s for s in standards}
        # chunks and their vectors are swapped together as one tuple, so a search running while an
        # upload is added or removed never pairs a chunk with the wrong row
        self._index = (list(chunks), np.asarray(embeddings, dtype=float))

    @property
    def chunks(self):
        return self._index[0]

    @property
    def matrix(self):
        return self._index[1]

    def add_records(self, records, chunks, embeddings, dim=None, fingerprint=""):
        old_chunks, old_m = self._index
        new = np.asarray(embeddings, dtype=float).reshape(len(chunks), -1)
        self.standards = {**self.standards, **{r["id"]: r for r in records}}
        self._index = (old_chunks + list(chunks), np.vstack([old_m, new]) if len(old_chunks) else new)

    def remove_record(self, record_id, fingerprint=""):
        old_chunks, old_m = self._index
        keep = [i for i, c in enumerate(old_chunks) if c["standard_id"] != record_id]
        self._index = ([old_chunks[i] for i in keep], old_m[keep])
        self.standards = {k: v for k, v in self.standards.items() if k != record_id}

    def vector_search(self, emb, k, domain=None):
        chunks, matrix = self._index
        scores = matrix @ np.asarray(emb, dtype=float)
        order = [i for i in np.argsort(-scores) if domain is None or chunks[i]["domain"] == domain]
        return [{**chunks[i], "score": float(scores[i])} for i in order[:k]]

    def chunks_for_standard(self, std_id, n=4):
        return [{**c, "score": 1.0} for c in self.chunks if c["standard_id"] == std_id][:n]

    def find_standards(self, numbers, domain=None):
        return [s["id"] for s in self.standards.values()
                if s["number"] in numbers and (domain is None or s["domain"] == domain)]

    def expand(self, std_ids):
        out = []
        for sid in std_ids:
            s = self.standards.get(sid)
            if not s:
                continue
            regs = []
            for r in s.get("regs", []):
                g = self.standards.get(r["id"])
                if g:
                    regs.append({"id": g["id"], "name": g["title"], "type": g.get("type", ""),
                                 "summary": g.get("summary", ""), "rel": r["rel"]})
            covers = [{"id": d, "title": self.standards[d]["title"]} for d in s.get("covers", [])
                      if d in self.standards][:12]
            out.append({
                "std": {k: s.get(k) for k in SCALAR_KEYS if s.get(k) not in (None, "")} | {"kind": s.get("kind", "standard")},
                "params": s.get("params", []), "tests": s.get("tests", []), "refs": s.get("refs", []),
                "products": s["products"], "regs": regs, "covers": covers, "facts": s.get("facts", []),
            })
        return out


def _connect_with_retry(cfg, tries: int = 8, delay: float = 3.0):
    import time

    last = None
    for _ in range(tries):
        try:
            return Neo4jStore(cfg.neo4j_uri, cfg.neo4j_user, cfg.neo4j_password, cfg.neo4j_database)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(delay)
    raise last


def dataset_fingerprint(standards: list[dict], embed_model: str) -> str:
    """Changes whenever any record (or the embedding model) changes."""
    blob = json.dumps({"model": embed_model, "records": standards}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_store(cfg, embedder, extra: list[dict] | None = None):
    """Prefer Neo4j (auto-ingesting the dataset on first run); fall back to the in-memory
    store so the demo never dies. Returns (store, status_message)."""
    from backend.chunking import build_chunks
    from backend.data import load_standards

    standards = load_standards() + list(extra or [])   # extra: uploaded documents
    chunks = build_chunks(standards)
    texts = [c["text"] for c in chunks]
    embs = embedder.embed_passages(texts)   # served from the vector file cache when unchanged
    if hasattr(embedder, "prune"):
        embedder.prune(texts)

    if cfg.has_neo4j:
        try:
            store = _connect_with_retry(cfg)
            fp = dataset_fingerprint(standards, cfg.embed_model)
            if not store.is_ready(fp):
                store.ingest(standards, chunks, embs, embedder.dim, reset=True, fingerprint=fp)
            return store, "Connected to Neo4j"
        except Exception as e:  # noqa: BLE001
            note = f"Neo4j unavailable ({type(e).__name__}) - using in-memory fallback."
    else:
        note = "No Neo4j credentials - using in-memory fallback."
    return LocalStore(standards, chunks, embs), note
