import argparse
import sys

from friday.retrieval.embedders import MODELS, Embedder


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.retrieval", description="Search over the graph.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_e = sub.add_parser("embed", help="write part vectors and the vector index for one or more models")
    p_e.add_argument("models", nargs="+", choices=sorted(MODELS))
    p_s = sub.add_parser("search", help="show the top records (and their best parts) for a question")
    p_s.add_argument("question")
    p_s.add_argument("--model", default="bge_base", choices=sorted(MODELS))
    p_s.add_argument("--top", type=int, default=5)
    p_s.add_argument("--no-rerank", action="store_true", help="vector search only (D-75 switch)")
    args = parser.parse_args()

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings

    s = load_settings()
    with GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password)) as driver, driver.session() as ses:
        if args.cmd == "embed":
            from friday.retrieval.store import embed_parts

            for key in args.models:
                n = embed_parts(ses, Embedder(MODELS[key]))
                print(f"{key}: {n} parts embedded and indexed")
            return 0
        from friday.retrieval.retrieve import Retriever

        retriever = Retriever(args.model, None if args.no_rerank else "minilm_l6")
        hits, trace = retriever.retrieve(ses, args.question, top=args.top)
        print(f"vector {trace['vector_ms']} ms" + (f", re-rank {trace['rerank_ms']} ms" if trace["reranker"] else ""))
        for i, h in enumerate(hits, 1):
            print(f"{i}. {h.record_id}  ({h.record_type})  score {h.score:.3f}")
            for cos, pid, kind in h.parts[:3]:
                print(f"     {cos:.3f} [{kind}] {pid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
