import os, sys
sys.path.insert(0, os.getcwd())
pre = {k: (k in os.environ) for k in ("GEMINI_API_KEY","GOOGLE_API_KEY","GEMINI_MODEL","LANGSMITH_TRACING")}
print("set in OS env before dotenv:", pre)
from dotenv import dotenv_values, find_dotenv
p = find_dotenv(); vals = dotenv_values(p)
print(".env found:", bool(p), "vars:", list(vals))
from backend.config import get_config, clean_key
cfg = get_config()
k = cfg.gemini_api_key
print("key set:", bool(k), "len ok:", len(k) > 30, "starts AIza:", k.startswith("AIza"), "has whitespace:", any(c.isspace() for c in k))
print("same as .env value:", k == clean_key(vals.get("GEMINI_API_KEY")))
print("model:", cfg.gemini_model)
print("LANGSMITH_TRACING:", os.getenv("LANGSMITH_TRACING"))
from backend.llm import start_llm
llm, st = start_llm(cfg)
print("start_llm:", st, "llm on:", llm is not None)
if llm:
    names = [m.name for m in llm.client.models.list() if "flash" in m.name or "pro" in m.name]
    print("available flash/pro models:", names[:40])
