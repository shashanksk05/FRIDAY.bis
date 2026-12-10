import sys, json
ROOT=r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"
sys.path.insert(0, ROOT)
from backend.data import load_standards
R={r["id"]:r for r in load_standards()}
for sid in ["IS 269:2015","IS 1786:2008","IS 2062:2011","IS 1489 (Part 1):2015","IS 455:2015","IS 12330:1988","IS 3812 (Part 1):2013","IS 16415:2015"]:
    r=R.get(sid)
    if not r: print("MISSING",sid); continue
    print("\n##",sid)
    for p in r["params"]:
        if p.get("kind")=="range" or p.get("value") is None or "strength" in p["metric"].lower() or "Yield" in p["metric"] or "Elong" in p["metric"] or "ensile" in p["metric"] or "arbon" in p["metric"] or p["metric"].startswith(("Sulphur","Phosph","S+P")) or "Fineness" in p["metric"]:
            print({k:v for k,v in p.items() if k!="id"})
print([k for k in R if "1489" in k or "8112" in k or "12269" in k])
