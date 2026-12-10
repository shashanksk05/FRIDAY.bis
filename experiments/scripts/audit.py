import sys, os, collections
ROOT = r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np
from dotenv import dotenv_values
env = dotenv_values(os.path.join(ROOT, ".env"))
for k in ["NEO4J_URI","NEO4J_PASSWORD","MONGODB_URI","REDIS_URL","EMBED_MODEL","VECTOR_CACHE_DIR","UPLOADS_DIR","HISTORY_DIR"]:
    print(k, "set" if env.get(k) else "not set")
from backend.data import load_standards
from backend.chunking import build_chunks
from backend.vector_cache import _key
from backend.persistence import FileDocStore
st = load_standards(); ups = FileDocStore().all()
print("records", len(st), "uploads(files)", len(ups))
ch = build_chunks(st + ups)
ids = [c["id"] for c in ch]
print("chunks", len(ch), "unique ids", len(set(ids)))
dup = [i for i,n in collections.Counter(ids).items() if n>1]; print("dup chunk ids", dup[:10])
rid = collections.Counter(s["id"] for s in st); print("dup record ids", [k for k,v in rid.items() if v>1])
pid = collections.Counter(p["id"] for s in st for p in s["params"]); print("params", sum(pid.values()), "dup param ids", [k for k,v in pid.items() if v>1][:5])
f = np.load(r"backend\cache\vectors\intfloat_multilingual-e5-small.npz")
keys = set(map(str,f["keys"])); v=f["vecs"]
print("npz", v.shape, v.dtype, "norms", float(np.linalg.norm(v,axis=1).min()), float(np.linalg.norm(v,axis=1).max()))
tk = {_key(c["text"]) for c in ch}
print("chunk texts unique", len(tk), "in cache", len(tk & keys), "stale in cache", len(keys - tk))
# word length dist
import statistics
wl=[len(c["text"].split()) for c in ch]; print("words/chunk min/med/max", min(wl), statistics.median(wl), max(wl))
# refs to unknown ids (stubs)
allids=set(rid); print("refs to unknown ids", sum(1 for s in st for r in s["refs"] if r["id"] not in allids))
print("regs to unknown", sum(1 for s in st for r in s.get("regs",[]) if r["id"] not in allids), "covers unknown", sum(1 for s in st for d in s.get("covers",[]) if d not in allids))
print("domains", collections.Counter(s["domain"] for s in st))
# raw sections headings dup within a record
print("dup headings within record", sum(1 for s in st if len({x['heading'] for x in s['sections']})!=len(s['sections'])))
