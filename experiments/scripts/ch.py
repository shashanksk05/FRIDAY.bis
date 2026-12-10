import sys; sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.data import load_standards
from backend.chunking import build_chunks
S=load_standards(); C=build_chunks(S)
for sid in ["IS 269:2015","IS 1786:2008","IS 4031 (Part 6):1988","Surveillance and enforcement"]:
    for c in C:
        if c["standard_id"]==sid: print(c["id"], "|", c["section"], "|", c["text"][:150].replace("\n"," "))
    print()
s=[x for x in S if x["id"]=="IS 1786:2008"][0]; print(s.get("regs"))
