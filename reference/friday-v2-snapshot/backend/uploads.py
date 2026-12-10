"""User-uploaded PDFs: text is extracted, checked, chunked, embedded and added to the live store.

An upload becomes one graph hub (a :Standard node in its own "uploads" domain) whose sections are
the PDF's pages. Nothing about it is trusted:
  - it gets its own id ("Uploaded: <title>"), so it can never overwrite an official record;
  - its compliance badge always reads "Uploaded - not verified" and the LLM is told to say so;
  - personal data is redacted and text that tries to give the model instructions is refused;
  - the PDF itself is not kept, only the extracted (redacted) text (MongoDB, or JSON files).
"""
from __future__ import annotations

import io
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend import guardrails as gr
from backend.compliance import UPLOADED_TYPE
from backend.data import COMPLIANCE_FIELDS, extract_numbers

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 150
MAX_UPLOADS = 25
MIN_CHARS = 200            # less text than this means a scanned PDF (no OCR here)
UPLOAD_RATE = (5, 300)     # 5 uploads per 5 minutes per client

_KEY_RE = re.compile(r"^[a-f0-9]{12}$")
_IS_TITLE_RE = re.compile(r"\bIS\s*[:\-]?\s*\d{2,5}(?:\s*\(\s*Part\s*\d+\s*\))?(?:\s*:\s*\d{4})?", re.I)


class UploadError(ValueError):
    """A problem with the file the user can fix; the message is shown to them."""


def uploads_enabled() -> bool:
    return os.getenv("UPLOADS_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")


def _clean(text: str) -> str:
    text = gr.normalise(text or "")
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()


def extract_pages(data: bytes) -> list[str]:
    """PDF bytes -> cleaned text per page. Raises UploadError with a user-facing reason."""
    if len(data) > MAX_BYTES:
        raise UploadError(f"The file is larger than {MAX_BYTES // (1024 * 1024)} MB.")
    if not data.lstrip()[:5] == b"%PDF-":
        raise UploadError("That file is not a PDF.")
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise UploadError("The PDF is password-protected. Upload an unlocked copy.")
        if len(reader.pages) > MAX_PAGES:
            raise UploadError(f"The PDF has {len(reader.pages)} pages; the limit is {MAX_PAGES}.")
        pages = [_clean(p.extract_text() or "") for p in reader.pages]
    except UploadError:
        raise
    except (PdfReadError, Exception) as e:  # noqa: BLE001 - any parser failure is a bad file for the user
        raise UploadError(f"The PDF could not be read ({type(e).__name__}).") from e
    if sum(len(p) for p in pages) < MIN_CHARS:
        raise UploadError("No readable text was found. Scanned PDFs (images of pages) are not supported.")
    return pages


def _guess_title(pages: list[str], filename: str) -> str:
    for line in pages[0].splitlines()[:25]:
        line = line.strip()
        if 12 <= len(line) <= 120 and sum(c.isalpha() for c in line) > len(line) * 0.5:
            return line
    return Path(filename).stem.replace("_", " ").replace("-", " ").strip()[:120] or "Untitled PDF"


def build_record(pages: list[str], filename: str, official: list[dict], title: str = "") -> dict:
    """Checked, redacted pages -> a normalised record shaped like an official standard."""
    joined = "\n".join(pages)
    if gr.is_injection(joined):
        raise UploadError("The PDF contains text that tries to give FRIDAY instructions, so it was not added.")
    if not gr.has_bis_terms(joined):
        raise UploadError("The PDF does not look like a BIS / Indian Standards document, so it was not added.")

    redacted, found = [], set()
    for p in pages:
        clean, hits = gr.redact_pii(p)
        redacted.append(clean)
        found.update(hits)

    key = uuid.uuid4().hex[:12]
    title = _clean(title)[:120] or _guess_title(redacted, filename)
    m = _IS_TITLE_RE.search(" ".join(redacted[:2]))
    detected = re.sub(r"\s+", " ", m.group(0)).strip() if m else ""

    # IS numbers it mentions that match official records -> REFERS_TO links in the graph
    by_number: dict[str, dict] = {}
    for s in official:
        if s.get("kind", "standard") == "standard" and s.get("number"):
            by_number.setdefault(s["number"], s)
    refs = [{"id": by_number[n]["id"], "title": by_number[n]["title"]}
            for n in extract_numbers(joined) if n in by_number][:12]

    sections = [{"heading": f"Page {i}", "text": t} for i, t in enumerate(redacted, 1) if len(t) >= 20]
    first = next((s["text"] for s in sections), "")
    rec = {
        "key": key, "id": f"Uploaded: {title} [{key[:6]}]", "kind": "standard", "domain": "uploads",
        # number stays empty so an upload never takes over an "IS 269" lookup from the official record
        "number": "", "detected_number": detected, "title": title, "year": None,
        "summary": first[:280] + ("..." if len(first) > 280 else ""),
        "product": "Uploaded document", "products": ["Uploaded document"],
        "params": [], "tests": [], "refs": refs, "regs": [], "sections": sections,
        "filename": Path(filename).name[:150], "pages": len(pages), "redacted": sorted(found),
        "uploaded_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    for f in COMPLIANCE_FIELDS:
        rec[f] = ""
    rec.update(status="Uploaded by a user; not checked against BIS records", source_type=UPLOADED_TYPE,
               source_title=rec["filename"], last_verified="")
    return rec


def public_view(rec: dict) -> dict:
    return {k: rec.get(k) for k in ("key", "id", "title", "filename", "pages", "detected_number",
                                    "uploaded_at", "redacted")} | {"sections": len(rec["sections"]),
                                                                  "links": [r["id"] for r in rec["refs"]]}


class UploadManager:
    """Owns the uploaded records (in MongoDB or files) and keeps the search store in step with them."""

    def __init__(self, store, embedder, official: list[dict], embed_model: str, docs=None):
        from backend.persistence import FileDocStore

        self.store, self.embedder, self.official, self.embed_model = store, embedder, official, embed_model
        self.docs = docs if docs is not None else FileDocStore()
        self.records = {r["key"]: r for r in self.docs.all() if r.get("source_type") == UPLOADED_TYPE}
        self._lock = threading.Lock()
        self.version = self._fingerprint()

    def _fingerprint(self) -> str:
        from backend.stores import dataset_fingerprint
        return dataset_fingerprint(self.all_records(), self.embed_model)

    def all_records(self) -> list[dict]:
        return self.official + list(self.records.values())

    def uploaded(self) -> list[dict]:
        return list(self.records.values())

    def list(self) -> list[dict]:
        return [public_view(r) for r in sorted(self.records.values(), key=lambda r: r["uploaded_at"], reverse=True)]

    def add(self, data: bytes, filename: str, title: str = "") -> dict:
        from backend.chunking import build_chunks

        pages = extract_pages(data)
        with self._lock:
            if len(self.records) >= MAX_UPLOADS:
                raise UploadError(f"There are already {MAX_UPLOADS} uploaded documents. Delete one first.")
            rec = build_record(pages, filename, self.official, title)
            chunks = build_chunks([rec])
            embs = self.embedder.embed_passages([c["text"] for c in chunks])
            self.docs.put(rec)
            self.records[rec["key"]] = rec
            try:
                self.store.add_records([rec], chunks, embs, self.embedder.dim, self._fingerprint())
            except Exception:
                self.records.pop(rec["key"], None)
                self.docs.delete(rec["key"])
                raise
            self.version = self._fingerprint()
        return public_view(rec) | {"chunks": len(chunks)}

    def remove(self, key: str) -> bool:
        if not _KEY_RE.match(key or ""):
            return False
        with self._lock:
            rec = self.records.pop(key, None)
            if not rec:
                return False
            self.store.remove_record(rec["id"], self._fingerprint())
            self.docs.delete(key)
            self.version = self._fingerprint()
        return True
