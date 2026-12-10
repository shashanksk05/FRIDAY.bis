"""Per-page PDF text: decode hex glyph codes, strip the download watermark, grade page quality.

Pure functions plus one reader, so each step can be tested and debugged on its own.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

# Some BIS PDFs use fonts whose glyphs are named /G<hex>, where the hex is the ASCII code
# ("/G43/G65" -> "Ce"). pypdf returns the names; decoding them recovers the real text.
_HEX_GLYPH = re.compile(r"/G([0-9A-Fa-f]{2})")

# BIS standards bought or downloaded via BSB Edge carry a per-download watermark naming the
# downloader (name, email, IP). It is personal data and must never reach the dataset (D-55).
_WATERMARK = re.compile(r"Free Standard provided by BIS via BSB Edge.*?\d{1,3}(?:\.\d{1,3}){3}\.?", re.S)
_WATERMARK_FALLBACK = re.compile(r"Free Standard provided by[^\n]*(?:\n[^\n]*@[^\n]*)?")
_WATERMARK_MARKERS = ("BSB Edge", "Free Standard provided by")

_TOKEN = re.compile(r"\S+")
_EDGE_PUNCT = "()[]{}.,;:'\"‘’“”"
_INNER_OK = set("'-.,±%/")

MIN_CHARS = 40  # fewer visible characters than this on a page = "empty" (cover pages, scans)
MIN_WORDLIKE = 0.6  # share of tokens that look like words or numbers; below this = "noisy"


class WatermarkError(RuntimeError):
    """Raised when watermark text survives stripping; extraction must stop rather than leak it."""


def decode_hex_glyphs(text: str) -> tuple[str, int]:
    """Replace /GXX glyph names by their characters. Returns (text, number of glyphs decoded)."""
    count = 0

    def _sub(m: re.Match[str]) -> str:
        nonlocal count
        count += 1
        return chr(int(m.group(1), 16))

    return _HEX_GLYPH.sub(_sub, text), count


def strip_watermark(text: str) -> tuple[str, int]:
    """Remove the BSB Edge download watermark. Returns (text, number removed).

    Raises WatermarkError if any marker is still present afterwards.
    """
    text, n1 = _WATERMARK.subn("", text)
    text, n2 = _WATERMARK_FALLBACK.subn("", text)
    if any(marker in text for marker in _WATERMARK_MARKERS):
        raise WatermarkError("watermark text survived stripping")
    return text, n1 + n2


def is_wordlike(token: str) -> bool:
    """A word in any script (Hindi included: letters plus vowel signs) or a number."""
    core = token.strip(_EDGE_PUNCT)
    if not core:
        return False
    cats = [unicodedata.category(c)[0] for c in core]
    if not any(c in "LN" for c in cats):
        return False
    return all(cat in "LMN" or ch in _INNER_OK for ch, cat in zip(core, cats, strict=True))


def wordlike_share(text: str) -> float:
    tokens = _TOKEN.findall(text)
    if not tokens:
        return 0.0
    return sum(1 for t in tokens if is_wordlike(t)) / len(tokens)


def grade(text: str, decoded_glyphs: int) -> str:
    """Page quality: empty | noisy | decoded | ok."""
    visible = len("".join(text.split()))
    if visible < MIN_CHARS:
        return "empty"
    if wordlike_share(text) < MIN_WORDLIKE:
        return "noisy"
    return "decoded" if decoded_glyphs else "ok"


@dataclass(frozen=True)
class Page:
    page: int  # 1-based
    quality: str
    chars: int
    wordlike: float
    decoded_glyphs: int
    watermarks_removed: int
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def clean_page(raw: str, page: int) -> Page:
    text, glyphs = decode_hex_glyphs(raw)
    text, marks = strip_watermark(text)
    text = text.strip()
    return Page(
        page=page,
        quality=grade(text, glyphs),
        chars=len(text),
        wordlike=round(wordlike_share(text), 3),
        decoded_glyphs=glyphs,
        watermarks_removed=marks,
        text=text,
    )


def read_pdf(path: Path) -> list[Page]:
    from pypdf import PdfReader

    # pypdf warns about fonts it cannot fully parse; the hex decoding above handles those.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    reader = PdfReader(path)
    return [clean_page(p.extract_text() or "", i) for i, p in enumerate(reader.pages, start=1)]
