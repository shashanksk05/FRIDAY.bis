import re

from backend.data import DOMAIN_LABELS


def split_text(text: str, max_words: int = 220, overlap: int = 30) -> list[str]:
    """Pack whole sentences into chunks of ~max_words, carrying ~overlap words forward."""
    sentences = [s for s in re.split(r"(?<=[.;])\s+", text.strip()) if s]
    chunks: list[str] = []
    cur: list[str] = []
    count = 0
    for sent in sentences:
        w = len(sent.split())
        if cur and count + w > max_words:
            chunks.append(" ".join(cur))
            carry: list[str] = []
            c = 0
            for prev in reversed(cur):
                pw = len(prev.split())
                if c + pw > overlap:
                    break
                carry.insert(0, prev)
                c += pw
            cur, count = carry, c
        cur.append(sent)
        count += w
    if cur:
        chunks.append(" ".join(cur))
    return chunks


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def build_chunks(standards: list[dict]) -> list[dict]:
    """Section-aware chunking. Every chunk is prefixed with 'IS id > Section | Title'
    so the embedding knows where the text came from."""
    chunks = []
    for s in standards:
        for sec in s["sections"]:
            for i, piece in enumerate(split_text(sec["text"])):
                chunks.append(
                    {
                        "id": f"{_slug(s['id'])}-{_slug(sec['heading'])}-{i}",
                        "standard_id": s["id"],
                        "section": sec["heading"],
                        "domain": s["domain"],
                        "text": f"{DOMAIN_LABELS.get(s['domain'], s['domain'])} | {s['id']} > {sec['heading']} | {s['title']}: {piece}",
                    }
                )
    return chunks
