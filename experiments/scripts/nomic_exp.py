import sys, json, time, numpy as np
ROOT = r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"
sys.path.insert(0, r"C:\Users\Shashank\AppData\Local\Temp\claude\s\627549392296\scratchpad\extlibs"); sys.path.insert(0, ROOT)
from backend.data import load_standards
from backend.chunking import build_chunks
from sentence_transformers import SentenceTransformer
recs = load_standards(); chunks = build_chunks(recs)
bysec = {}
for c in chunks: bysec.setdefault(c["standard_id"], {}).setdefault(c["section"], []).append(c["text"])
rec_text = {k: "\n".join(" ".join(v) for v in s.values()) for k, s in bysec.items()}
t0=time.time()
m = SentenceTransformer("nomic-ai/nomic-embed-text-v1.5", trust_remote_code=True); m.max_seq_length = 8192
import torch
def _ext_mask(self, attention_mask, input_shape, *a, **k):   # helper removed from newer transformers
    em = attention_mask[:, None, None, :].to(dtype=self.dtype)
    return (1.0 - em) * torch.finfo(self.dtype).min
type(m[0].auto_model).get_extended_attention_mask = _ext_mask
print(f"model loaded in {time.time()-t0:.0f}s, max_seq_length {m.max_seq_length}")
D = lambda xs: m.encode(["search_document: "+x for x in xs], normalize_embeddings=True, batch_size=4)
ids = list(rec_text)
t0=time.time(); R = D([rec_text[i] for i in ids]); tr=time.time()-t0
t0=time.time(); C = D([c["text"] for c in chunks]); tc=time.time()-t0
print(f"embedded 102 whole records in {tr:.0f}s, {len(chunks)} parts in {tc:.0f}s (CPU)")
sid=[c["standard_id"] for c in chunks]
qs=[q for q in json.load(open(sys.argv[1])) if q["expect"]]
def parent(s):
    agg={}
    for i in np.argsort(-s)[:40]: agg.setdefault(sid[i],[]).append(float(s[i]))
    return sorted(agg,key=lambda k: sorted(agg[k],reverse=True)[0]+0.3*sum(sorted(agg[k],reverse=True)[1:3])/2,reverse=True)
def rrf(*ranks):
    sc={}
    for r in ranks:
        for p,x in enumerate(r): sc[x]=sc.get(x,0)+1/(60+p)
    return sorted(sc,key=sc.get,reverse=True)
res={k:[0,0] for k in ("nomic: one vector per whole record","nomic: parts -> whole record","nomic: both fused (RRF)")}
fails={k:[] for k in res}
for q in qs:
    qv=m.encode(["search_query: "+q["q"]],normalize_embeddings=True)[0]
    r1=[ids[i] for i in np.argsort(-(R@qv))]; r2=parent(C@qv)
    for k,r in zip(res,(r1,r2,rrf(r1,r2))):
        res[k][0]+=r[0] in q["expect"]; res[k][1]+=any(x in q["expect"] for x in r[:3])
        if r[0] not in q["expect"]: fails[k].append(f'#{q["id"]} got {r[0]}')
n=len(qs)
for k,(a,b) in res.items(): print(f"  {k:38s} hit@1 {a}/{n} ({a/n:.0%})  hit@3 {b}/{n} ({b/n:.0%})")
for k,f in fails.items(): print("  misses,",k,":",f)
