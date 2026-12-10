import sys, dataclasses, os
ROOT=r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY"; sys.path.insert(0, ROOT); os.chdir(ROOT)
from backend.config import get_config; from backend.embeddings import Embedder; from backend.vector_cache import CachedEmbedder
from backend.stores import build_store; from backend.rag import Friday, _words; from backend import pipeline
from backend.data import extract_numbers
cfg=dataclasses.replace(get_config(), neo4j_uri="", neo4j_password="")
emb=CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model); store,_=build_store(cfg, emb, [])
fr=Friday(store, emb, None)
def show(q, n=8):
    pool=store.vector_search(emb.embed_query(q), 20, None)
    qw=_words(q); docs=[_words(h["text"]) for h in pool]
    df={w:sum(w in d for d in docs) for w in qw}; ws=sum(1/(1+df[w]) for w in qw) or 1
    rows=[(h["score"], 0.8*sum(1/(1+df[w]) for w in qw if w in d)/ws, h["standard_id"], h["section"]) for h,d in zip(pool,docs)]
    print("Q:",q, "| qw:",sorted(qw)); 
    for r in sorted(rows,key=lambda r:-(r[0]+r[1]))[:n]: print("  vec=%.3f kw=%.3f  %s > %s"%r)
    allv=store.vector_search(emb.embed_query(q), 600, None)
    rk=[i for i,h in enumerate(allv) if "8042" in h["standard_id"]][:3]
    print("  IS 8042 vector ranks:", rk)
show("What is the initial setting time requirement for white cement?")
show("What is the minimum 28-day compressive strength of 53 grade OPC under IS 269?",6)
print([ (c["section"]) for c in store.chunks if c["standard_id"]=="IS 8042:2015"])
print([c["text"][:400] for c in store.chunks if c["standard_id"]=="IS 8042:2015"][:3])
# relevance floor margin, more multilingual + near-domain off-topic
for q in ["सीमेंट पर आईएसआई मार्क क्यों जरूरी है?","टीएमटी सरिया Fe 500D क्या है?","ಸಿಮೆಂಟ್ ಗುಣಮಟ್ಟ ಹೇಗೆ ಪರೀಕ್ಷಿಸುವುದು?","ಉಕ್ಕಿನ ಬಾರ್‌ಗಳಿಗೆ ಬಿಐಎಸ್ ಪ್ರಮಾಣಪತ್ರ ಬೇಕೆ?","சிமெண்ட் ஐஎஸ்ஐ முத்திரை இல்லாமல் விற்கலாமா?",
          "What is the price of cement in Delhi today?","How do I make concrete at home?","Best mobile phone under 20000","Is gold hallmarking mandatory?","Which Bollywood movie released this week?","How strong is a bridge?","Tell me a joke about engineers",
          "The cricket score is 269 for 4, who is winning?","My house number is 1786, how do I renew my passport?"]:
    st=pipeline.run(fr,q,[],4,None); print("%.3f"%st.get("top_score",0), st.get("blocked_by"), st.get("named"), q, "->", [h["standard_id"] for h in st.get("hits",[])][:3])
print(extract_numbers("The cricket score is 269 for 4"), extract_numbers("Is 500D better than 500?"))
