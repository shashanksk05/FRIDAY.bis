"""Gemini calls that must return a given schema (D-25, D-71).

Chain: model 1 with response_schema → validate → retry once → model 2 → give up (caller shows a safe
"couldn't confirm" card). A reply cut off at the token limit counts as a failure. Every attempt is returned as a
plain dict for the trace (D-28); the API key is never part of it. Free-tier pacing: calls to the same model are
spaced to stay under its per-minute limit, and a 429 waits for the server's retry delay (bounded).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from friday.config.settings import Settings, load_settings

T = TypeVar("T", bound=BaseModel)

PRIMARY = "gemini-3.5-flash-lite"
ESCALATION = "gemini-3.5-flash"  # thinks before answering: needs a larger token budget
MIN_INTERVAL = {PRIMARY: 4.5, ESCALATION: 6.5}  # seconds between calls (free tier: ~15 and ~10 per minute)
MAX_429_WAIT = 90
SERVER_BACKOFF = (5, 15, 30)  # seconds before retrying a 5xx reply


@dataclass
class StructuredResult:
    value: BaseModel | None
    attempts: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.value is not None

    @property
    def model(self) -> str | None:
        return next((a["model"] for a in reversed(self.attempts) if a["status"] == "ok"), None)


class GeminiClient:
    def __init__(self, settings: Settings | None = None, client=None):
        self._settings = settings
        self._client = client  # injectable for tests
        self._last_call: dict[str, float] = {}

    def _api(self):
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=(self._settings or load_settings()).gemini_api_key)
        return self._client

    def _pace(self, model: str) -> None:
        wait = MIN_INTERVAL.get(model, 4.0) - (time.monotonic() - self._last_call.get(model, -1e9))
        if wait > 0:
            time.sleep(wait)
        self._last_call[model] = time.monotonic()

    def _call(self, model: str, system: str, prompt: str, schema: type[BaseModel], max_tokens: int):
        from google.genai import errors, types

        if model == ESCALATION:
            max_tokens = max(max_tokens, 4096)
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0,
            max_output_tokens=max_tokens,
        )
        for attempt in range(4):
            self._pace(model)
            try:
                return self._api().models.generate_content(model=model, contents=prompt, config=config)
            except errors.ServerError:  # 5xx, e.g. 503 "high demand": temporary, so back off and retry
                if attempt == 3:
                    raise
                time.sleep(SERVER_BACKOFF[attempt])
            except errors.ClientError as e:
                if e.code != 429 or "per day" in str(e):  # a daily cap will not clear by waiting
                    raise
                delay = re.search(r"retry in ([\d.]+)s", str(e))
                time.sleep(min(MAX_429_WAIT, float(delay.group(1)) + 1 if delay else 30))
        raise RuntimeError("rate limited or unavailable four times")

    def structured(
        self,
        system: str,
        prompt: str,
        schema: type[T],
        models: tuple[str, ...] = (PRIMARY, PRIMARY, ESCALATION),
        max_tokens: int = 512,
    ) -> StructuredResult:
        result = StructuredResult(None)
        for model in models:
            t0 = time.perf_counter()
            attempt = {"model": model, "status": "error", "ms": 0.0}
            try:
                resp = self._call(model, system, prompt, schema, max_tokens)
                cand = resp.candidates[0] if resp.candidates else None
                finish = str(getattr(cand, "finish_reason", "") or "")
                attempt["finish_reason"] = finish.rsplit(".", 1)[-1]
                text = resp.text or ""
                attempt["raw"] = text[:2000]
                if "MAX_TOKENS" in finish:
                    attempt["error"] = "cut off at the token limit"
                else:
                    result.value = schema.model_validate(json.loads(text))
                    attempt["status"] = "ok"
            except (ValidationError, json.JSONDecodeError) as e:
                attempt["error"] = f"invalid reply: {str(e)[:300]}"
            except Exception as e:  # network, quota, API errors: recorded, then the next attempt
                attempt["error"] = f"{type(e).__name__}: {str(e)[:300]}"
            attempt["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            result.attempts.append(attempt)
            if result.ok:
                break
        return result
