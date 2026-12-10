import sys, json, dataclasses, logging, statistics
ROOT=r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"; sys.path.insert(0, ROOT)
import os; os.chdir(ROOT)
from backend.config import get_config; from backend.embeddings import Embedder; from backend.vector_cache import CachedEmbedder
from backend.stores import build_store; from backend.rag import Friday, _BOILERPLATE; from backend import pipeline
cfg=get_config()
try: cfg=dataclasses.replace(cfg, neo4j_uri="", neo4j_password="")   # force local in-memory store
except Exception as e: print("cfg replace failed", e)
emb=CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model); store,note=build_store(cfg, emb, []); print(note)
fr=Friday(store, emb, None)
Q=json.load(open(sys.argv[1], encoding="utf-8"))
out=[]
for item in Q:
    st=pipeline.run(fr, item["q"], item.get("history",[]), 4, None)
    hits=st.get("hits",[])
    retrieved=[h["standard_id"] for h in hits[:4]]   # the diversified top-k from retrieve
    exp=set(item["expect"])
    r={"id":item["id"],"cat":item["cat"],"path":">".join(st["path"]),"blocked":st.get("blocked_by"),
       "top":round(st.get("top_score",0),3),"named":st.get("named",[]),
       "hits":[(h["standard_id"],h["section"],round(float(h.get("score",0)),3)) for h in hits],
       "std_ids":st.get("std_ids",[]),"graph_ids":st.get("graph_ids",[])}
    if exp:
        r["hit1"]= bool(retrieved) and retrieved[0] in exp
        r["hit4"]= any(s in exp for s in retrieved)
        r["hit_ctx"]= any(h["standard_id"] in exp for h in hits)
        r["irrelevant4"]= sum(1 for s in retrieved if s not in exp)
        r["boiler4"]=sum(1 for h in hits[:4] if h["section"] in _BOILERPLATE)
    out.append(r)
json.dump(out, open(sys.argv[2],"w",encoding="utf-8"), ensure_ascii=False, indent=1)
for r in out:
    print(f"#{r['id']:2} {r['cat']:9} top={r['top']} blk={r['blocked']} h1={r.get('hit1')} h4={r.get('hit4')} ctx={r.get('hit_ctx')} irr={r.get('irrelevant4')} bp={r.get('boiler4')} named={r['named']}")
    print("    path:", r["path"])
    for h in r["hits"]: print("     ", h)
    print("    graph_ids:", r["graph_ids"])
