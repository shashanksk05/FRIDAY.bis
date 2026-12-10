import sys, json, statistics as st
sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.data import load_standards
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("intfloat/multilingual-e5-small")
recs = load_standards()
sizes = sorted((len(tok.encode(json.dumps(r, ensure_ascii=False))), r["id"]) for r in recs)
n = [s for s,_ in sizes]
print("records", len(n), "| tokens per whole record: min", n[0], "median", st.median(n), "p90", n[int(.9*len(n))], "max", n[-1])
print("records over 512 tokens (e5 limit):", sum(x>512 for x in n), "| all records total:", sum(n))
print("largest 5:", sizes[-5:])
keys = {}
for r in recs:
    for k in ("regs","refs","tests","covers","parents","params","products"):
        if r.get(k): keys[k] = keys.get(k,0)+len(r[k])
print("explicit link fields in JSON:", keys)
