"""Answer cache and rate limits: Redis when REDIS_URL is set and reachable, in-memory otherwise.

Answer cache: a repeated stand-alone question (no earlier turns) is answered from the cache, which
saves LLM quota and time. The key includes the dataset version, so adding or deleting an uploaded
PDF, or changing the data, makes old answers unreachable; they then expire on their own (TTL).
Only clean answers are cached: never guardrail refusals, fallbacks or answers with a warning note.

Rate limits: in Redis they survive restarts and are shared by several server processes.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
import uuid
from collections import OrderedDict

from backend import guardrails as gr

log = logging.getLogger("friday")

ANSWER_TTL = 24 * 3600
MEMORY_MAX = 500


def answer_key(version: str, llm_label, question: str, k: int, domain: str | None) -> str:
    q = " ".join(gr.normalise(question).lower().split())
    raw = json.dumps([version, str(llm_label or "off"), q, k, domain or ""], ensure_ascii=False)
    return "friday:answer:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


class MemoryCache:
    name = "In-memory"

    def __init__(self, max_items: int = MEMORY_MAX):
        self._d: OrderedDict[str, tuple[float, str]] = OrderedDict()
        self._max = max_items
        self._lock = threading.Lock()

    def get(self, key: str):
        with self._lock:
            hit = self._d.get(key)
            if not hit:
                return None
            if hit[0] < time.time():
                del self._d[key]
                return None
            self._d.move_to_end(key)
            return json.loads(hit[1])

    def set(self, key: str, value, ttl: int = ANSWER_TTL):
        with self._lock:
            self._d[key] = (time.time() + ttl, json.dumps(value, ensure_ascii=False))
            self._d.move_to_end(key)
            while len(self._d) > self._max:
                self._d.popitem(last=False)


class RedisCache:
    name = "Redis"

    def __init__(self, client):
        self.r = client

    def get(self, key: str):
        try:
            raw = self.r.get(key)
            return json.loads(raw) if raw else None
        except Exception:  # noqa: BLE001 - a cache miss is always safe
            return None

    def set(self, key: str, value, ttl: int = ANSWER_TTL):
        try:
            self.r.set(key, json.dumps(value, ensure_ascii=False), ex=ttl)
        except Exception:  # noqa: BLE001
            pass


class RedisRateLimiter:
    """Sliding window in a Redis sorted set per client. If Redis stops answering, falls back to an
    in-process limiter instead of blocking everyone or letting everything through."""

    def __init__(self, client, limit: int = gr.RATE_LIMIT, window: float = gr.RATE_WINDOW_SEC, name: str = "chat"):
        self.r, self.limit, self.window, self.prefix = client, limit, window, f"friday:rate:{name}:"
        self.fallback = gr.RateLimiter(limit, window)

    def allow(self, client: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        key = self.prefix + client
        try:
            p = self.r.pipeline()
            p.zremrangebyscore(key, 0, now - self.window)
            p.zcard(key)
            _, count = p.execute()
            if count >= self.limit:
                return False
            p = self.r.pipeline()
            p.zadd(key, {f"{now}:{uuid.uuid4().hex[:8]}": now})
            p.expire(key, int(self.window) + 1)
            p.execute()
            return True
        except Exception:  # noqa: BLE001
            return self.fallback.allow(client)


def connect_redis(url: str, client_factory=None):
    """Returns (client, note). client is None when Redis is not configured or not reachable."""
    if not url:
        return None, "Redis not configured - answer cache and rate limits are kept in memory."
    try:
        if client_factory is None:
            import redis
            client_factory = redis.Redis.from_url
        client = client_factory(url, socket_connect_timeout=3, socket_timeout=3, decode_responses=True)
        client.ping()
        return client, "Connected to Redis"
    except Exception as e:  # noqa: BLE001
        log.warning("Redis unavailable (%s) - using memory", type(e).__name__)
        return None, f"Redis unavailable ({type(e).__name__}) - answer cache and rate limits are kept in memory."


def build_cache(cfg, upload_rate: tuple[int, int], client_factory=None):
    """Returns (answer_cache, chat_limiter, upload_limiter, note)."""
    client, note = connect_redis(cfg.redis_url, client_factory)
    if client is None:
        return MemoryCache(), gr.RateLimiter(), gr.RateLimiter(*upload_rate), note
    return (RedisCache(client), RedisRateLimiter(client), RedisRateLimiter(client, *upload_rate, name="upload"), note)
