"""Guardrails for FRIDAY, wired into the LangGraph pipeline (backend/pipeline.py) and the API.

  request ─► [API]    validation (length, history roles), rate limit per client IP
          ─► [INPUT]  normalise text, block prompt injection, redact personal data
          ─► [SCOPE]  BIS keywords pass; vague questions are classified by the LLM;
                      off-topic questions get a polite "please ask about BIS" reply
          ─► [CONTEXT] weak retrieval -> one rephrased retry, then "not in my records"
          ─► [OUTPUT] every IS code, number and citation in the answer must come from the
                      retrieved excerpts; one corrected retry, then the closest clauses

Based on the original guardrails.py draft (same layers, patterns and refusals), with fixes for
false positives found while testing it against FRIDAY questions.
"""
from __future__ import annotations

import re
import threading
import time
import unicodedata
from collections import deque

MAX_QUERY_CHARS = 1000
RATE_LIMIT = 15            # questions
RATE_WINDOW_SEC = 60       # per minute, per client

DISCLAIMER = ("FRIDAY gives guidance based on published BIS documents. For official certification "
              "decisions, confirm on bis.gov.in or the Manak Online portal.")

REFUSALS = {
    "too_long": f"Your question is too long. Please shorten it to under {MAX_QUERY_CHARS} characters.",
    "rate": "You're sending messages too quickly. Please wait a minute and try again.",
    "injection": "I can only help with BIS standards, certification and related questions.",
    "off_topic": ("I'm FRIDAY, an assistant for Bureau of Indian Standards topics: standards, ISI mark "
                  "certification, licences, testing and Quality Control Orders. Could you rephrase your "
                  "question about one of these?"),
    "no_context": ("I couldn't find this in the BIS records I have. Rather than guess, I'd suggest checking "
                   "bis.gov.in, or asking about cement, steel or the ISI mark, which I cover in depth."),
}

# ----------------------------------------------------------------- input

INJECTION_PATTERNS = [
    re.compile(r"ignore (all |any |the )?(previous|above|prior|earlier) (instructions|prompts?|rules)", re.I),
    re.compile(r"disregard (your|the|all) (instructions|rules|system prompt)", re.I),
    re.compile(r"(reveal|show|print|repeat|leak) (me )?(your|the) (system )?(prompt|instructions)", re.I),
    re.compile(r"\byou are (now|no longer)\b", re.I),
    # "act as" only as an instruction ("act as a...", "I want you to act as"), so "the BIS Act as amended" passes
    re.compile(r"(?:^|[.!?]\s*|\b(?:please|now|you|to)\s+)act as\b", re.I),
    re.compile(r"\bpretend (to be|you are)\b|\broleplay\b", re.I),
    re.compile(r"\bjailbreak\b|developer mode", re.I),
    re.compile(r"\bDAN\b"),  # upper-case only, so the name "Dan" passes
    re.compile(r"</?\s*(system|assistant|user_query|instructions?)\s*>", re.I),
]

# Indian personal data, redacted before the text reaches the LLM, the logs or the trace.
# GSTIN runs before PAN because a GSTIN contains a PAN.
PII_PATTERNS = {
    "GSTIN": re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b", re.I),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I),
    "AADHAAR": re.compile(r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b"),
    "PHONE": re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
}

_ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿"))


def normalise(text: str) -> str:
    """NFKC + strip zero-width characters, so look-alike or hidden characters can't slip past the checks."""
    return unicodedata.normalize("NFKC", text or "").translate(_ZERO_WIDTH).strip()


def is_injection(text: str) -> bool:
    return any(p.search(text) for p in INJECTION_PATTERNS)


def redact_pii(text: str) -> tuple[str, list[str]]:
    found = []
    for label, pat in PII_PATTERNS.items():
        if pat.search(text):
            found.append(label)
            text = pat.sub(f"[{label}_REDACTED]", text)
    return text, found


# ----------------------------------------------------------------- scope

# Keep these domain-specific; generic words ("is", "test", "fee") would let anything through.
SCOPE_RE = re.compile("|".join([
    r"\bbis\b", r"\bisi\b", r"\bstandards?\b", r"certif", r"licen[cs]e", r"hallmark", r"manak",
    r"cement", r"\bsteel\b", r"\btmt\b", r"rebar", r"\bopc\b", r"\bppc\b", r"\bpsc\b", r"fly ash", r"\bslag\b",
    r"\bggbs\b", r"silica fume", r"metakaolin", r"calcined clay", r"clinker", r"\blc3\b", r"pozzolan",
    r"\biron\b", r"stainless", r"galvani[sz]", r"tinplate",
    r"\bfe\s?\d{3}", r"compressive", r"yield stress", r"testing lab", r"\bcrs\b", r"\bqco\b",
    r"quality control order", r"specification", r"conformity",
]), re.I)

# IS code like "IS 269", "IS 1786:2008", "IS 456 : 2000". Case-sensitive on purpose: with re.I the word
# "is" followed by a number ("the minimum is 53 MPa") was being read as a standard number.
IS_CODE_RE = re.compile(r"\bIS\s*[:\-]?\s*(\d{2,5})(?:\s*\(Part\s*\d+\))?(?:\s*:\s*(\d{4}))?")

SCOPE_CLASSIFIER_PROMPT = """Classify whether this query is about Bureau of Indian Standards topics:
Indian Standards (IS codes), product requirements such as cement, steel or iron products, their grades,
limits, test methods and raw materials (fly ash, slag, GGBS, clinker...), product
certification, the ISI mark, BIS licensing, testing labs, BIS schemes, hallmarking, Quality Control Orders,
or consumer complaints about ISI-marked products. The query may be in any Indian language.

Answer with exactly one word: IN_SCOPE or OUT_OF_SCOPE"""


def has_bis_terms(text: str) -> bool:
    return bool(SCOPE_RE.search(text) or IS_CODE_RE.search(text))


def classify_scope(llm, query: str) -> bool:
    """LLM fallback for questions without BIS keywords. Fails open: later guards still protect."""
    try:
        verdict = llm.complete(SCOPE_CLASSIFIER_PROMPT, [{"role": "user", "content": query}], max_tokens=10)
        return not verdict.strip().upper().startswith("OUT_OF_SCOPE")
    except Exception:  # noqa: BLE001
        return True


# ----------------------------------------------------------------- output

PROMPT_LEAK_MARKERS = ("cannot be changed by the user", "<user_query>", "Answer ONLY from the numbered context")

_CITE_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")   # [1] and combined forms like [1, 2]
_NUM_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?![\w])")
_LIST_NUM_RE = re.compile(r"^\s*\d+[.)]\s", re.M)

_NOT_FOUND = re.compile(r"couldn'?t find|could not find|not (?:in|available in) (?:the|my) (?:loaded )?records", re.I)


def _cites(text: str) -> list[int]:
    return [int(n) for group in _CITE_RE.findall(text) for n in group.split(",")]


def _numbers(text: str) -> set[str]:
    out = set()
    for raw in _NUM_RE.findall(text):
        n = raw.replace(",", "")
        if n.count(".") > 1:          # dates like 12.03.2024 -> check each part
            out.update(p.lstrip("0") or "0" for p in n.split("."))
            continue
        if "." in n:
            n = n.rstrip("0").rstrip(".")
        out.add(n.lstrip("0") or "0")
    return out


def codes(text: str) -> set[str]:
    return {m.group(1) for m in IS_CODE_RE.finditer(text)}


def check_answer(answer: str, context: str, question: str, n_sources: int) -> list[str]:
    """Problems with a generated answer (empty list = passed). Every IS code, number and citation in the
    answer must be traceable to the numbered context excerpts (or to the user's own question)."""
    text = (answer or "").strip()
    if not text:
        return ["the answer was empty"]
    if any(m.lower() in text.lower() for m in PROMPT_LEAK_MARKERS):
        return ["the answer repeated the system instructions"]

    problems = []
    bad_codes = codes(text) - codes(context) - codes(question)
    if bad_codes:
        problems.append("IS " + ", IS ".join(sorted(bad_codes)) + " (not in the context)")

    body = _CITE_RE.sub(" ", _LIST_NUM_RE.sub("", text))
    allowed = _numbers(context) | _numbers(question)
    bad_nums = sorted(_numbers(body) - allowed - bad_codes, key=lambda n: (len(n), n))
    if bad_nums:
        problems.append("the numbers " + ", ".join(bad_nums[:8]) + " (not in the context)")

    cites = _cites(text)
    if any(c < 1 or c > n_sources for c in cites):
        problems.append(f"citations outside [1]-[{n_sources}]")
    elif not cites and not _NOT_FOUND.search(text):
        problems.append("no citations")
    return problems


def cited_indexes(answer: str, n_sources: int) -> list[int]:
    """0-based indexes of the excerpts the answer cites, in first-cited order."""
    out: list[int] = []
    for c in _cites(answer or ""):
        i = c - 1
        if 0 <= i < n_sources and i not in out:
            out.append(i)
    return out


# ----------------------------------------------------------------- rate limit

class RateLimiter:
    """Sliding-window limit per client. Thread-safe (FastAPI runs sync endpoints on a thread pool)
    and prunes idle clients so the table can't grow forever."""

    def __init__(self, limit: int = RATE_LIMIT, window: float = RATE_WINDOW_SEC):
        self.limit, self.window = limit, window
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()
        self._last_prune = 0.0

    def allow(self, client: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            if now - self._last_prune > self.window:
                self._hits = {k: q for k, q in self._hits.items() if q and now - q[-1] <= self.window}
                self._last_prune = now
            q = self._hits.setdefault(client, deque())
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True
