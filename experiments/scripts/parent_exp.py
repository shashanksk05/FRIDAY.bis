import sys, json, statistics as st, numpy as np
ROOT = r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"; sys.path.insert(0, ROOT)
from backend.config import get_config
from backend.data import load_standards
from backend.chunking import build_chunks
from backend.embeddings import Embedder
from backend.vector_cache import CachedEmbedder
cfg = get_config()
base = Embedder(cfg.embed_model); emb = CachedEmbedder(base, cfg.embed_model)
recs = load_standards(); chunks = build_chunks(recs)
C = np.asarray(emb.embed_passages([c["text"] for c in chunks]))
sid = [c["standard_id"] for c in chunks]
# plain-text record = its sections joined (dedupe overlapped chunk text by section)
bysec = {}
for c in chunks: bysec.setdefault(c["standard_id"], {}).setdefault(c["section"], []).append(c["text"])
rec_text = {k: "\n".join(" ".join(v) for v in secs.values()) for k, secs in bysec.items()}
tok = base.model.tokenizer
toks = sorted(len(tok.encode(t)) for t in rec_text.values())
print(f"PLAIN-TEXT record size (tokens): min {toks[0]}, median {st.median(toks)}, p90 {toks[int(.9*len(toks))]}, max {toks[-1]}")
for lim in (512, 2048, 8192): print(f"  fit in {lim}: {sum(t<=lim for t in toks)}/{len(toks)}")
ids = list(rec_text); R = np.asarray(base.embed_passages([rec_text[i] for i in ids]))  # e5 truncates at 512
qs = [q for q in json.load(open(sys.argv[1])) if q["expect"]]
def rank_chunks(s):            # current style: standards in order of their best chunk
    out=[]; 
    for i in np.argsort(-s):
        if sid[i] not in out: out.append(sid[i])
    return out
def rank_parent(s, mode):
    agg={}
    for i in np.argsort(-s)[:40]: agg.setdefault(sid[i], []).append(float(s[i]))
    if mode=="max": key=lambda k: max(agg[k])
    else: key=lambda k: sorted(agg[k],reverse=True)[0]+0.3*sum(sorted(agg[k],reverse=True)[1:3])/2
    return sorted(agg, key=key, reverse=True)
res={m:[0,0] for m in ("chunk top-k (today, vector only)","parent: max of parts","parent: max + support","one vector per record (truncated 512)")}
ctx=[]
for q in qs:
    qv=np.asarray(base.embed_query(q["q"])); s=C@qv
    rankings={"chunk top-k (today, vector only)":rank_chunks(s),"parent: max of parts":rank_parent(s,"max"),
              "parent: max + support":rank_parent(s,"sup"),"one vector per record (truncated 512)":[ids[i] for i in np.argsort(-(R@qv))]}
    for m,r in rankings.items():
        res[m][0]+= r[0] in q["expect"]; res[m][1]+= any(x in q["expect"] for x in r[:3])
    top3=rankings["parent: max + support"][:3]; ctx.append(sum(len(tok.encode(rec_text[i])) for i in top3))
n=len(qs); print(f"\nRETRIEVAL on {n} in-scope questions (record-level):")
for m,(a,b) in res.items(): print(f"  {m:40s} hit@1 {a}/{n} ({a/n:.0%})   hit@3 {b}/{n} ({b/n:.0%})")
print(f"\nTokens sent to LLM if top-3 WHOLE records are returned: median {st.median(ctx)}, max {max(ctx)}")
