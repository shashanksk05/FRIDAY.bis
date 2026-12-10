import sys, json, collections, statistics, re
ROOT=r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"
sys.path.insert(0, ROOT)
from backend.data import load_standards
from backend.chunking import build_chunks
recs=load_standards()
ids=[r["id"] for r in recs]
print("total",len(recs),"dup ids",[i for i,c in collections.Counter(ids).items() if c>1])
idset=set(ids)
nums=collections.defaultdict(list)
for r in recs:
    if r["kind"]=="standard": nums[r["number"]].append(r["id"])
print("dup numbers",{k:v for k,v in nums.items() if len(v)>1})
# dangling
def resolve(x):
    if x in idset: return True
    return False
for fld in ("refs","tests","regs"):
    dang=collections.Counter(); per=collections.defaultdict(list)
    for r in recs:
        for t in r.get(fld,[]):
            if t["id"] not in idset: dang[t["id"]]+=1; per[t["id"]].append(r["id"])
    tot=sum(len(r.get(fld,[])) for r in recs)
    print(f"\n{fld}: total {tot}, dangling {sum(dang.values())} ({len(dang)} unique)")
    for k,v in dang.most_common(): print("  ",repr(k),v, per[k][:3])
for fld in ("covers","parents"):
    dang=[(r["id"],c) for r in recs for c in r.get(fld,[]) if c not in idset]
    tot=sum(len(r.get(fld,[])) for r in recs)
    print(f"\n{fld}: total {tot}, dangling {len(dang)}"); 
    for d in dang: print("  ",d)
rels=collections.Counter(t["rel"] for r in recs for t in r.get("regs",[])); print("rels",rels)
# depth
print("\n== depth ==")
rows=[]
for r in recs:
    tl=sum(len(s["text"]) for s in r["sections"])
    rows.append((len(r["params"]),len(r["tests"]),len(r["refs"]),len(r.get("facts",[])),tl,r["id"],r["kind"]))
rows.sort(key=lambda x:(x[0]+x[1]+x[2]+x[3], x[4]))
for x in rows[:12]: print(x)
tls=[x[4] for x in rows]; print("text len min/med/max",min(tls),statistics.median(tls),max(tls))
print("params total",sum(x[0] for x in rows),"tests",sum(x[1] for x in rows),"refs",sum(x[2] for x in rows))
# authored (non-boilerplate) text
auth=[]
for r in recs:
    raw=json.loads(json.dumps(r))
authored={}
import pathlib
for f in pathlib.Path(ROOT,"backend","data").glob("*_standards.json"):
    j=json.loads(f.read_text(encoding="utf-8"))
    for r in j["standards"]+j["regulations"]:
        authored[r["id"]]=sum(len(s["text"]) for s in r.get("sections",[]))
a=sorted(authored.items(),key=lambda x:x[1]); print("authored text min/med/max",a[0],statistics.median([v for _,v in a]),a[-1]); print("thinnest authored",a[:12])
# chunks
ch=build_chunks(recs)
print("\n== chunks ==",len(ch))
per=collections.Counter(c["standard_id"] for c in ch)
print("per record min/med/max",min(per.values()),statistics.median(per.values()),max(per.values()), per.most_common(3))
L=[len(c["text"]) for c in ch]; print("len min/med/max",min(L),statistics.median(L),max(L), "p10",sorted(L)[len(L)//10])
print("chunk id dups",[k for k,v in collections.Counter(c["id"] for c in ch).items() if v>1][:10])
sec=collections.Counter(c["section"] for c in ch); print("top sections",sec.most_common(8))
boiler={"Regulatory status","Certification and licence","Marking and legal sale","Source and verification"}
nb=sum(1 for c in ch if c["section"] in boiler); print("boilerplate-generated chunks",nb, f"{nb/len(ch):.0%}")
# near-dup: normalise IDs/titles out
def norm(c):
    t=c["text"].split(": ",1)[1] if ": " in c["text"] else c["text"]
    sid=c["standard_id"]
    t=t.replace(sid,"X")
    t=re.sub(r"IS \d+[^ ,.)]*","IS#",t); t=re.sub(r"\d+","#",t)
    return t
grp=collections.defaultdict(list)
for c in ch: grp[(c["section"],norm(c))].append(c["standard_id"])
d=[(k[0],len(v)) for k,v in grp.items() if len(v)>1]
d.sort(key=lambda x:-x[1]); print("identical-after-normalising groups",len(d), "chunks involved",sum(n for _,n in d)); print(d[:12])
# shingle jaccard
def sh(t): w=t.lower().split(); return set(zip(w,w[1:],w[2:]))
S=[(c,sh(norm(c))) for c in ch]
hi=0; ex=[]
for i in range(len(S)):
    for j in range(i+1,len(S)):
        a,b=S[i][1],S[j][1]
        if not a or not b: continue
        jac=len(a&b)/len(a|b)
        if jac>=0.8 and S[i][0]["standard_id"]!=S[j][0]["standard_id"]:
            hi+=1
            if len(ex)<6 and S[i][0]["section"] not in boiler: ex.append((S[i][0]["id"],S[j][0]["id"],round(jac,2)))
print("cross-record pairs jaccard>=0.8",hi, "non-boilerplate examples",ex)
# mismatched edition
for r in recs:
    if r["kind"]=="standard" and r.get("source_type","").startswith("Standard text"):
        pass
print("\nscanned-copy records",sum(1 for r in recs if r.get("source_type","").startswith("Standard text")))
for r in recs:
    if "details below from" in r.get("status",""): print("  edition mismatch",r["id"],"|",r["status"])
