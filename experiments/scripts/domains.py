import sys; sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.config import get_config; from backend.embeddings import Embedder; from backend.vector_cache import CachedEmbedder
from backend.stores import build_store; from backend.rag import Friday; from backend import pipeline
cfg=get_config(); emb=CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model); store,_=build_store(cfg, emb, [])
fr=Friday(store, emb, None)
for q in ["What is the setting time of cement?", "Is ISI mark mandatory for cement?", "What is the purity of 22 carat gold hallmark?", "Penalty for selling steel without ISI mark"]:
    st=pipeline.run(fr,q,[],4,None)
    print("\nQ:",q,"| top",round(st.get("top_score",0),3),"| path end:",st["path"][-1])
    for h in st.get("hits",[]): print("  ",h["domain"],"|",h["standard_id"],"|",h["section"],"|",round(float(h["score"]),2))
    print("   graph:",st.get("graph_ids"))
