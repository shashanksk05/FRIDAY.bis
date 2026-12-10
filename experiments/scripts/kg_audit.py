import sys, json
sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
import os; os.chdir(r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
import logging; logging.disable(logging.WARNING)
from backend.config import get_config
from backend.embeddings import Embedder
from backend.vector_cache import CachedEmbedder
from backend.stores import build_store
from backend.rag import Friday
from backend.viz import graph_model, chart_payload
from backend.pipeline import run

cfg = get_config(); emb = CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model)
store, note = build_store(cfg, emb, [])
print("store", store.name, note)
fr = Friday(store, emb, None)
QS = ["What is the 28-day compressive strength of OPC 53 under IS 269?",
      "Compare Fe 500 and Fe 500D",
      "Is ISI mark mandatory for OPC cement?",
      "What is the penalty for selling without ISI mark?",
      "IS 4031 setting time test"]
for q in QS:
    print("\n" + "=" * 100 + "\nQ:", q)
    s = run(fr, q, [], 4, None)
    print("path:", ">".join(s["path"]), "| top_score:", round(s.get("top_score", 0), 3), "| named:", s.get("named"))
    print("std_ids:", s.get("std_ids"), "| graph_ids:", s.get("graph_ids"))
    ans = fr.ask(q)
    print("--- answer text ---\n" + ans.text[:900])
    print("--- sources ---")
    for i, c in enumerate(ans.chunks, 1):
        print(f" [{i}] {c['standard_id']} | {c['section']} | score={c.get('score',0):.3f} | {c['text'][:110]!r}")
    shown = [x["std"]["id"] for x in ans.graph]
    g = graph_model(ans.graph, shown[:2]); c = chart_payload(ans.graph)
    print("--- graph ---")
    for st in g["standards"]:
        cats = ", ".join(f"{k['key']}:{len(k['items'])}" for k in st["categories"])
        tot = sum(len(k["items"]) for k in st["categories"])
        print(f" {st['id']} kind={st['kind']} hl={st['highlight']} badge={(st['badge'] or {}).get('level')} prods={st['products'][:4]} items={tot} [{cats}]")
    print(" links:", json.dumps(g["links"]))
    print("--- charts ---")
    if c["strength"]:
        print(" strength ages", c["strength"]["ages"], [s_["name"] for s_ in c["strength"]["series"]])
    for cm in c["compare"]:
        print(f"  compare {cm['metric']} ({cm['unit']},{cm['kind']}):", [(x['name'], x['value']) for x in cm["series"]])
