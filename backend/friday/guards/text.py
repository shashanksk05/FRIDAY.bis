"""Normalisation and personal-data redaction (D-27), run before anything else sees the question.

Normalising first means look-alike or hidden characters cannot slip past the later checks. Redaction happens
before the question reaches Gemini, the logs or the trace. Patterns come from v2; GSTIN runs before PAN because
a GSTIN contains a PAN.
"""

from __future__ import annotations

import re
import unicodedata

_ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿"))

PII_PATTERNS = {
    "GSTIN": re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b", re.I),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I),
    "AADHAAR": re.compile(r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b"),
    # Indian mobiles: optional +91 / 91 / 0 prefix; 10 digits, plain or split 5+5 by a space or hyphen
    "PHONE": re.compile(r"(?<![\w+])(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\w)"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
}


def normalise(text: str) -> str:
    """NFKC + strip zero-width characters + collapse whitespace."""
    text = unicodedata.normalize("NFKC", text or "").translate(_ZERO_WIDTH)
    return " ".join(text.split())


PLACEHOLDER = {"GSTIN": "GSTIN", "PAN": "PAN", "AADHAAR": "Aadhaar number", "PHONE": "phone number", "EMAIL": "email"}


def redact(text: str) -> tuple[str, dict[str, int]]:
    """Replace personal data with a plain '(… removed)' note; returns the text and counts (never the values).

    Plain words, not [TAGS]: bracketed tags look like prompt markup and made the injection classifier fire."""
    counts: dict[str, int] = {}
    for kind, pattern in PII_PATTERNS.items():
        text, n = pattern.subn(f"({PLACEHOLDER[kind]} removed)", text)
        if n:
            counts[kind] = n
    return text, counts


_NOTE = re.compile(r"\s*\((?:" + "|".join(re.escape(v) for v in PLACEHOLDER.values()) + r") removed\)")


def strip_redactions(text: str) -> str:
    return " ".join(_NOTE.sub("", text).split())
