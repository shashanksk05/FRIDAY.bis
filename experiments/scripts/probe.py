import json, sys, logging
sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.config import get_config
from backend.embeddings import Embedder
from backend.vector_cache import CachedEmbedder
from backend.stores import build_store
from backend.data import load_standards
from backend.rag import Friday
from backend import pipeline

cfg = get_config()
emb = CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model)
store, note = build_store(cfg, emb, [])
fr = Friday(store, emb, None)
q = "What is the 28-day compressive strength of 53 grade OPC under IS 269?"
st = pipeline.run(fr, q, [], 4, None)
print("PATH:", st["path"])
print("top_score(raw vector):", round(st["top_score"],3), "| named:", st["named"], "| retried:", st.get("retried"))
print("graph_ids:", st["graph_ids"])
print("--- hits (what the API calls 'sources') ---")
for i,h in enumerate(st["hits"],1):
    print(i, h["standard_id"], "|", h["section"], "| score", round(float(h.get("score",0)),3))
print("--- text returned to user (no LLM => extractive) ---")
print(st["text"])
