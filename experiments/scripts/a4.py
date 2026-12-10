import sys
sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.data import load_standards
R=load_standards()
for n in ["269","1489","455","3466","6452","6909","8041","8042","8043","8229","12330","12600","16415","16993","18189","15895","1786","2062","14650","8112","12269"]:
    print(n,[r["id"] for r in R if r.get("number")==n])
for r in R:
  if r["kind"]=="standard": print(r["id"],"|",r["source_type"],"|",r["source_url"][-60:])
