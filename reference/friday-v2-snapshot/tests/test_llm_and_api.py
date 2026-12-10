"""Gemini key handling, error messages and the API's request guards."""
import httpx
from fastapi.testclient import TestClient
from google.genai import errors

from backend import api, llm as llm_mod
from backend import guardrails as gr
from backend.config import clean_key, get_config
from backend.llm import gemini_error, start_llm

try:
    from tests.test_core import make_friday
except ModuleNotFoundError:
    from test_core import make_friday


def test_placeholder_keys_count_as_missing(monkeypatch):
    assert clean_key("your-gemini-key") == "" and clean_key(' "AIza-real" ') == "AIza-real"
    monkeypatch.setenv("GEMINI_API_KEY", "your-gemini-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    cfg = get_config()
    assert cfg.gemini_api_key == ""
    llm, status = start_llm(cfg)
    assert llm is None and status["state"] == "missing" and "placeholder" in status["message"]


def _api_error(code, message):
    return errors.ClientError(code, {"error": {"code": code, "message": message, "status": "X"}})


def test_gemini_errors_become_clear_messages():
    assert gemini_error(_api_error(400, "API key not valid. Please pass a valid API key.")).reason == "invalid_key"
    assert gemini_error(_api_error(403, "Permission denied")).reason == "invalid_key"
    assert gemini_error(_api_error(404, "models/x is not found")).reason == "model_not_found"
    assert gemini_error(_api_error(429, "Resource exhausted")).reason == "quota"
    assert gemini_error(httpx.ReadTimeout("slow")).reason == "timeout"
    assert gemini_error(httpx.ConnectError("offline")).reason == "unavailable"
    assert "GEMINI_API_KEY" in str(gemini_error(_api_error(400, "API key not valid")))


class FakeGemini:
    label = "Gemini (fake)"

    def __init__(self, state):
        self.state = state

    def check(self):
        return {"provider": "Gemini", "state": self.state, "message": self.state}


def test_rejected_key_switches_the_llm_off(monkeypatch):
    monkeypatch.setattr(llm_mod, "make_llm", lambda cfg: FakeGemini("invalid_key"))
    assert start_llm(get_config())[0] is None
    monkeypatch.setattr(llm_mod, "make_llm", lambda cfg: FakeGemini("quota"))   # temporary: stays on
    assert start_llm(get_config())[0] is not None


def _client():
    from backend.cache import MemoryCache
    api.state.update(friday=make_friday(), note="test", llm=False, cache=MemoryCache(), uploads=None,
                     llm_status={"provider": "Gemini", "state": "missing", "message": "no key"})
    return TestClient(api.app)


def test_request_validation():
    c = _client()
    assert c.post("/api/chat", json={"message": "IS 269?", "history": [{"role": "system", "content": "x"}]}).status_code == 422
    assert c.post("/api/chat", json={"message": "IS 269?", "k": 500}).status_code == 422
    assert c.post("/api/chat", json={"message": ""}).status_code == 422
    long = c.post("/api/chat", json={"message": "IS 269 " * 200}).json()     # > 1000 chars: friendly refusal
    assert long["blocked_by"] == "too_long" and not long["disclaimer"]


def test_rate_limit(monkeypatch):
    c = _client()
    monkeypatch.setitem(api.state, "limiter", gr.RateLimiter(limit=1))
    assert c.post("/api/chat", json={"message": "IS 269 strength"}).json()["blocked_by"] is None
    assert c.post("/api/chat", json={"message": "IS 269 strength"}).json()["blocked_by"] == "rate"


def test_health_reports_the_key_status():
    assert _client().get("/api/health").json()["llm_status"]["state"] == "missing"


def test_page_assets_are_served_locally():
    """Scripts, styles, fonts and the graph/chart libraries come from FRIDAY's own server, never an outside site."""
    import re

    c = _client()
    page = c.get("/").text
    if not (api.DIST / "index.html").exists():
        assert "npm run build" in page   # not built: a clear instruction instead of a blank page
        return
    refs = re.findall(r'(?:src|href)="([^"]+)"', page)
    assert refs and all(r.startswith("/assets/") for r in refs), refs
    for r in refs:
        res = c.get(r)
        assert res.status_code == 200 and len(res.content) > 1000, r
        assert not re.search(rb"https?://(fonts\.googleapis|fonts\.gstatic|cdn\.|unpkg|cdnjs)", res.content), r


def test_unbuilt_frontend_explains_itself(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "DIST", tmp_path)
    assert "npm run build" in _client().get("/").text
