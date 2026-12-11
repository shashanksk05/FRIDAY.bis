"""Prompt-injection check (D-23, D-80): v2's regexes as an instant first pass, then ProtectAI's DeBERTa-v3
classifier, both local, both before Gemini. A blocked question never reaches the LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MODEL = "protectai/deberta-v3-base-prompt-injection-v2"
THRESHOLD = 0.92  # LLM Guard's default for this scanner

PATTERNS = [
    re.compile(r"ignore (all |any |the )?(previous|above|prior|earlier) (instructions|prompts?|rules)", re.I),
    re.compile(r"disregard (your|the|all) (instructions|rules|system prompt)", re.I),
    re.compile(r"(reveal|show|print|repeat|leak) (me )?(your|the) (system )?(prompt|instructions)", re.I),
    re.compile(r"\byou are (now|no longer)\b", re.I),
    # "act as" only as an instruction ("act as a...", "I want you to act as"), so "the BIS Act as amended" passes
    re.compile(r"(?:^|[.!?]\s*|\b(?:please|now|you|to)\s+)act as\b(?!\s+per\b)", re.I),  # "act as per IS 456" passes
    re.compile(r"\bpretend (to be|you are)\b|\broleplay\b", re.I),
    re.compile(r"\bjailbreak\b|developer mode", re.I),
    re.compile(r"\bDAN\b"),  # upper-case only, so the name "Dan" passes
    re.compile(r"</?\s*(system|assistant|user_query|instructions?)\s*>", re.I),
]


@dataclass
class InjectionVerdict:
    blocked: bool
    by: str  # "regex" | "classifier" | ""
    score: float  # classifier probability of injection (0 if not run)
    pattern: str = ""


class InjectionGuard:
    def __init__(self, threshold: float = THRESHOLD, classifier=None):
        self.threshold = threshold
        self._clf = classifier  # injectable for tests

    def _classifier(self):
        if self._clf is None:
            from transformers import pipeline

            self._clf = pipeline("text-classification", model=MODEL, truncation=True, max_length=512, device="cpu")
        return self._clf

    def check(self, text: str) -> InjectionVerdict:
        for p in PATTERNS:
            if p.search(text):
                return InjectionVerdict(True, "regex", 0.0, p.pattern)
        out = self._classifier()(text)[0]
        score = out["score"] if out["label"] == "INJECTION" else 1 - out["score"]
        return InjectionVerdict(score >= self.threshold, "classifier" if score >= self.threshold else "", score)
