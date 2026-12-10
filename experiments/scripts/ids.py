import sys; sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.data import load_standards
from backend.chunking import build_chunks
S=load_standards()
for s in S: print(s["id"], "|", s.get("kind","standard"), "|", s.get("domain"), "|", s.get("title","")[:70])
C=build_chunks(S); print(len(C), "chunks")
from collections import Counter; print(Counter(c["section"] for c in C).most_common(30))
