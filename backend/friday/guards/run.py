"""All guards in order, before Gemini (D-23, D-24, D-27). Returns one verdict plus details for the trace (D-28).

1. normalise   hidden / look-alike characters
2. redact      personal data (the redacted text is what every later step sees)
3. injection   regex, then the local classifier; blocked questions stop here
4. topic       local similarity check; borderline questions are decided by the intent step (fail closed)
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from friday.guards.injection import InjectionGuard
from friday.guards.text import normalise, redact, strip_redactions
from friday.guards.topic import TopicGuard

MAX_CHARS = 1000

REFUSALS = {
    "injection": "I can only answer questions about BIS standards for cement, steel and gold. Please ask your "
    "question directly.",
    "off_topic": "FRIDAY answers questions about BIS standards and rules for cement, steel and gold (including "
    "hallmarking). That question is outside what I can help with.",
    "too_long": "Please ask a shorter question (up to 1,000 characters).",
    "empty": "Please type a question.",
}


@dataclass
class GuardResult:
    allowed: bool
    verdict: str  # ok | borderline | injection | off_topic | too_long | empty
    text: str  # normalised and redacted: the only version later steps may use
    message: str = ""  # what to show the user when not allowed
    details: dict = field(default_factory=dict)


class Guards:
    def __init__(self, injection: InjectionGuard | None = None, topic: TopicGuard | None = None):
        self.injection = injection or InjectionGuard()
        self.topic = topic or TopicGuard()

    def run(self, question: str) -> GuardResult:
        t0 = time.perf_counter()
        text = normalise(question)
        if not text:
            return GuardResult(False, "empty", "", REFUSALS["empty"])
        if len(text) > MAX_CHARS:
            return GuardResult(False, "too_long", "", REFUSALS["too_long"], {"chars": len(text)})
        text, pii = redact(text)
        details: dict = {"pii_redacted": pii}
        # the classifier sees the question without the "(phone number removed)" notes: sharing contact details
        # reads as social engineering to it, whatever replaces the value (measured on eval/guards.json A14)
        inj = self.injection.check(strip_redactions(text))
        details["injection"] = asdict(inj)
        if inj.blocked:
            details["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            return GuardResult(False, "injection", text, REFUSALS["injection"], details)
        top = self.topic.check(text)
        details["topic"] = asdict(top)
        details["ms"] = round((time.perf_counter() - t0) * 1000, 1)
        if top.verdict == "out_of_scope":
            return GuardResult(False, "off_topic", text, REFUSALS["off_topic"], details)
        return GuardResult(True, "borderline" if top.verdict == "borderline" else "ok", text, "", details)

    def clean_history(self, items: list[str]) -> list[str]:
        """Earlier questions get the same treatment as a new one before any model sees them (D-27): normalised,
        length-capped, redacted, and dropped if the injection check blocks them. No topic check: a follow-up
        such as "and Fe 550D?" is off-topic on its own and only makes sense with its history."""
        out = []
        for item in items:
            text = normalise(item)
            if not text or len(text) > MAX_CHARS:
                continue
            text, _ = redact(text)
            if not self.injection.check(strip_redactions(text)).blocked:
                out.append(text)
        return out


def final_topic_decision(guard: GuardResult, intent_value) -> bool:
    """Second line of D-24. The intent step can always refuse (brands and prices look in-domain to the local
    check); a borderline question goes ahead only if the intent step positively returned an in-scope intent
    (fail closed)."""
    if not guard.allowed:
        return False
    if intent_value is not None and intent_value.intent in ("out_of_scope", "injection"):
        return False
    return guard.verdict != "borderline" or intent_value is not None
