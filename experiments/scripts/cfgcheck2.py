import os, sys
sys.path.insert(0, os.getcwd())
from dotenv import dotenv_values
vals = dotenv_values(os.path.join(os.getcwd(), ".env"))
from backend.config import get_config, clean_key
envk = clean_key(vals.get("GEMINI_API_KEY"))
osg = clean_key(os.environ.get("GOOGLE_API_KEY"))
cfg = get_config()
k = cfg.gemini_api_key
print("env file vars:", list(vals))
print("dotenv GEMINI_API_KEY non-placeholder:", bool(envk), "| raw empty:", not (vals.get("GEMINI_API_KEY") or "").strip())
print("OS GOOGLE_API_KEY non-placeholder:", bool(osg))
print("cfg key set:", bool(k), "| source=.env:", bool(envk) and k == envk, "| source=OS GOOGLE_API_KEY:", bool(osg) and k == osg)
print("env-file key == OS google key:", bool(envk) and envk == osg)
print("os.environ GEMINI_API_KEY now set:", "GEMINI_API_KEY" in os.environ)
