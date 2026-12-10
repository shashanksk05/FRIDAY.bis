"""LLM provider (Gemini). It exposes .complete(system, messages, max_tokens) -> str, .label and .status.

.complete() raises LLMError, whose message is safe to show to users and says what went wrong
(wrong key, quota reached, timeout...) instead of a bare exception class name.
"""
from langsmith import traceable


class LLMError(RuntimeError):
    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason  # invalid_key | model_not_found | quota | unavailable | timeout | empty | error


def gemini_error(e: Exception) -> LLMError:
    """Turn a google-genai / network exception into a clear, user-safe LLMError."""
    from google.genai import errors
    import httpx

    if isinstance(e, LLMError):
        return e
    if isinstance(e, errors.APIError):
        msg = (e.message or "").lower()
        if e.code in (401, 403) or (e.code == 400 and "api key" in msg):
            return LLMError("invalid_key", "The Gemini API key was rejected. Check GEMINI_API_KEY in .env "
                                           "(get a key at aistudio.google.com/apikey).")
        if e.code == 404:
            return LLMError("model_not_found", "The Gemini model was not found. Check GEMINI_MODEL in .env.")
        if e.code == 429:
            return LLMError("quota", "Gemini's rate limit or free quota was reached. Please try again in a minute.")
        if e.code >= 500:
            return LLMError("unavailable", "Gemini is temporarily unavailable. Please try again shortly.")
        return LLMError("error", f"Gemini returned an error ({e.code}).")
    if isinstance(e, httpx.TimeoutException):
        return LLMError("timeout", "Gemini took too long to respond. Please try again.")
    if isinstance(e, httpx.TransportError):
        return LLMError("unavailable", "Could not reach Gemini. Check the internet connection.")
    return LLMError("error", f"Gemini call failed ({type(e).__name__}).")


class Gemini:
    TIMEOUT_MS = 30_000

    def __init__(self, api_key: str, model: str):
        from google import genai
        from google.genai import types

        self.client = genai.Client(api_key=api_key, http_options=types.HttpOptions(
            timeout=self.TIMEOUT_MS,
            # free-tier rate limits (429) and brief outages are retried with backoff
            retry_options=types.HttpRetryOptions(attempts=3, initial_delay=2.0, max_delay=10.0,
                                                 http_status_codes=[429, 500, 502, 503, 504]),
        ))
        self.model = model
        self.label = f"Gemini ({model})"
        self.status = {"provider": "Gemini", "model": model, "state": "unchecked", "message": "Not checked yet."}

    def _set(self, state: str, message: str) -> dict:
        self.status = {**self.status, "state": state, "message": message}
        return self.status

    def check(self) -> dict:
        """Validate the key and the model name. models.get generates nothing, so it costs no quota."""
        try:
            self.client.models.get(model=self.model)
        except Exception as e:  # noqa: BLE001
            err = gemini_error(e)
            return self._set(err.reason, str(err))
        return self._set("ok", "API key valid and model available.")

    @traceable(run_type="llm", name="Gemini")
    def complete(self, system: str, messages: list[dict], max_tokens: int = 800) -> str:
        from google.genai import types

        contents = [
            types.Content(role="user" if m["role"] == "user" else "model",
                          parts=[types.Part(text=m["content"])])
            for m in messages
        ]
        try:
            resp = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                # Gemini 3 models may spend part of the budget on thinking, so leave headroom.
                # low temperature = less creative = fewer invented facts
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.1,
                                                   max_output_tokens=max_tokens * 3),
            )
        except Exception as e:  # noqa: BLE001
            err = gemini_error(e)
            self._set(err.reason, str(err))
            raise err from e
        text = (resp.text or "").strip()
        if not text:
            raise LLMError("empty", "Gemini returned an empty response (it may have been blocked by its safety filter).")
        if self.status["state"] != "ok":
            self._set("ok", "API key valid and model available.")
        return text


def make_llm(cfg):
    """Gemini when its key is set, otherwise None (FRIDAY then shows the closest clauses)."""
    if cfg.gemini_api_key:
        return Gemini(cfg.gemini_api_key, cfg.gemini_model)
    return None


def start_llm(cfg):
    """Build and validate the LLM at startup -> (llm or None, status dict).

    A key that is rejected, or a model name that doesn't exist, switches the LLM off so the status
    shown in the UI is truthful; temporary problems (quota, network) keep it on."""
    llm = make_llm(cfg)
    if llm is None:
        return None, {"provider": "Gemini", "model": cfg.gemini_model, "state": "missing",
                      "message": "No Gemini API key is set (or it is still a placeholder value). "
                                 "Add GEMINI_API_KEY to .env; until then FRIDAY shows the closest clauses."}
    status = llm.check() if hasattr(llm, "check") else llm.status
    if status["state"] in ("invalid_key", "model_not_found"):
        return None, status
    return llm, status
