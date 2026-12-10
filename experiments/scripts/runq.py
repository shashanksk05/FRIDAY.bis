import os, sys, json, time
sys.path.insert(0, os.getcwd())
from backend.config import get_config
from backend.embeddings import Embedder
from backend.vector_cache import CachedEmbedder
from backend.stores import build_store
from backend.rag import Friday
from backend.llm import start_llm
from backend import pipeline, guardrails as gr

cfg = get_config()
emb = CachedEmbedder(Embedder(cfg.embed_model), cfg.embed_model)
store, note = build_store(cfg, emb, [])
llm, status = start_llm(cfg)
print("store:", store.name, note, "| llm:", status["state"], status["model"], flush=True)
fr = Friday(store, emb, llm)

calls = []
orig = llm.complete
def wrapped(system, messages, max_tokens=800):
    t = time.perf_counter()
    try:
        out = orig(system, messages, max_tokens)
        calls.append({"kind": system[:40], "max_tokens": max_tokens, "secs": round(time.perf_counter()-t, 2), "out": out})
        return out
    except Exception as e:
        calls.append({"kind": system[:40], "error": f"{type(e).__name__}: {getattr(e,'reason','')} {e}", "secs": round(time.perf_counter()-t, 2)})
        raise
llm.complete = wrapped

Q1 = "What is the minimum compressive strength of 53 grade OPC cement at 28 days?"
QS = [
 ("strength_53", Q1, []),
 ("fe500_vs_500d", "What is the difference between Fe 500 and Fe 500D TMT bars?", []),
 ("isi_cement_legal", "Is it legal to sell cement without the ISI mark?", []),
 ("penalty", "What is the penalty under the BIS Act for selling products without a valid ISI mark?", []),
 ("licence_howto", "How do I get a BIS licence to use the ISI mark on my product?", []),
 ("is4031_setting", "How is the setting time of cement tested as per IS 4031?", []),
 ("hindi", "क्या सीमेंट पर ISI मार्क होना ज़रूरी है? जुर्माना कितना है?", []),
 ("followup_43", "what about 43 grade?", None),   # history filled from Q1's answer
 ("not_in_data", "What are the BIS requirements and test standard for LED bulbs?", []),
 ("ppc_flyash", "How much fly ash is allowed in Portland Pozzolana Cement?", []),
]
results = []
first_answer = None
for qid, q, hist in QS:
    if hist is None:
        hist = [{"role": "user", "content": Q1}, {"role": "assistant", "content": first_answer or ""}]
    calls.clear()
    qn, red = gr.redact_pii(gr.normalise(q))
    t = time.perf_counter()
    try:
        s = pipeline.run(fr, qn, hist, 4, None)
    except Exception as e:
        results.append({"id": qid, "q": q, "crash": f"{type(e).__name__}: {e}"}); print(qid, "CRASH", e); continue
    secs = round(time.perf_counter() - t, 2)
    hits = s.get("hits", [])
    rec = {"id": qid, "q": q, "history": bool(hist), "path": s["path"], "attempts": s.get("attempts", 0),
           "problems_final": s.get("problems", []), "blocked_by": s.get("blocked_by"), "generated": s.get("generated"),
           "note": s.get("note", ""), "search_q": s.get("search_q"), "secs": secs,
           "extractive": "extractive" in s["path"] or (s.get("generated") is False and not s.get("blocked_by")),
           "answer": s.get("text", ""),
           "excerpts": [{"n": i, "std": h["standard_id"], "section": h["section"], "text": h["text"]} for i, h in enumerate(hits, 1)],
           "graph_ids": s.get("graph_ids", []),
           "llm_calls": list(calls)}
    # re-run check on every generated attempt
    ctx = pipeline._context(hits)
    rec["attempt_checks"] = [gr.check_answer(c["out"], ctx, qn + " " + (s.get("search_q") or ""), len(hits))
                             for c in calls if c.get("kind","").startswith("You are FRIDAY") and "out" in c]
    results.append(rec)
    if qid == "strength_53": first_answer = rec["answer"]
    print(f"== {qid} | {secs}s | path={'>'.join(s['path'])} | attempts={rec['attempts']} | problems={rec['problems_final']} | calls={len(calls)}", flush=True)
    time.sleep(4)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "friday_gemini_audit.json")
json.dump({"model": status["model"], "llm_state": status["state"], "store": store.name, "results": results},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("saved", out)
