"""python -m backend.ingest [--reset]   -> chunk, embed and load the dataset into Neo4j."""
import argparse

from backend.chunking import build_chunks
from backend.config import get_config
from backend.data import load_standards
from backend.embeddings import Embedder
from backend.vector_cache import CachedEmbedder
from backend.persistence import build_persistence
from backend.stores import Neo4jStore, dataset_fingerprint


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="delete existing FRIDAY nodes first (use this when the dataset changed)")
    args = ap.parse_args()

    cfg = get_config()
    if not cfg.has_neo4j:
        raise SystemExit("Set NEO4J_URI / NEO4J_PASSWORD in .env first (see README.md, Environment Variables).")

    docs, _, _ = build_persistence(cfg)
    standards = load_standards() + docs.all()  # uploads too, so the fingerprint matches the server's
    chunks = build_chunks(standards)
    print(f"{len(standards)} records (standards + regulations/procedures) -> {len(chunks)} chunks")

    print(f"Embedding with {cfg.embed_model} ...")
    emb = CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model)
    vectors = emb.embed_passages([c["text"] for c in chunks])

    print("Loading into Neo4j ...")
    store = Neo4jStore(cfg.neo4j_uri, cfg.neo4j_user, cfg.neo4j_password, cfg.neo4j_database)
    store.ingest(standards, chunks, vectors, emb.dim, reset=args.reset,
                 fingerprint=dataset_fingerprint(standards, cfg.embed_model))
    info = store.summary()
    print("Nodes:", info["nodes"])
    print("Relationships:", info["relationships"])
    print("Done. Graph + vector index are ready. Open the Aura Console > Query / Explore to see them.")


if __name__ == "__main__":
    main()
