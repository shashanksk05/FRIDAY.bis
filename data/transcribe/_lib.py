"""Shared helpers for the transcription scripts (dataset step 5, D-49).

Scripts import this with an explicit sys.path entry because they run with `python3 -I`.
Pages are PDF page numbers of data/raw files; `page_of` finds them in data/extracted so a
citation is never typed by hand. It fails loudly if the phrase is missing.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1]
EXTRACTED = DATA / "extracted"
CSV = DATA / "csv"

REQ_FIELDS = [
    "id", "standard_id", "grade_id", "group", "metric", "metric_label", "limit_type", "value", "value_max", "unit",
    "original_text", "condition", "size_min_mm", "size_max_mm", "age_h", "formula", "amended_by", "history",
    "test_method_id", "source_id", "page", "clause", "table", "review", "review_note",
]
TABLE_FIELDS = {
    "standards": ["id", "is_number", "part", "year", "title", "plain_name", "category", "kind", "status", "summary",
                  "source_id"],
    "grades": ["id", "standard_id", "code", "plain_description", "added_by", "status", "source_id", "page", "clause"],
    "requirements": REQ_FIELDS,
    "test_methods": ["id", "standard_id", "title", "plain_summary", "source_id", "page", "clause"],
    "amendments": ["id", "standard_id", "number", "issued", "summary", "source_id"],
    "links": ["from_id", "rel", "to_id", "valid_from", "valid_until", "source_id", "clause", "note"],
    "regulations": ["id", "kind", "number", "title", "issued", "published", "in_force_from", "summary", "source_id"],
    "regulation_items": ["id", "regulation_id", "serial", "is_number", "product", "standard_ref", "hs_codes",
                         "exclusions", "in_force_from", "in_force_text", "source_id", "page", "review", "review_note"],
    "provisions": ["id", "regulation_id", "topic", "plain_rule", "original_text", "value", "unit", "condition",
                   "amended_by", "history", "clause", "source_id", "page", "confidence", "review", "review_note"],
    "districts": ["id", "state_code", "state", "district", "regulation_id", "source_id", "page", "review_note"],
}

_pages_cache: dict[str, dict[int, str]] = {}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def pages(source_id: str) -> dict[int, str]:
    stem = source_id.removeprefix("src:")
    if stem not in _pages_cache:
        path = EXTRACTED / f"{stem}.jsonl"
        _pages_cache[stem] = {(p := json.loads(line))["page"]: _norm(p["text"]) for line in path.open()}
    return _pages_cache[stem]


def page_of(source_id: str, phrase: str, after: int = 0) -> int:
    """First page (after `after`) of source_id whose text contains phrase (whitespace/case-insensitive)."""
    target = _norm(phrase)
    for n, text in sorted(pages(source_id).items()):
        if n > after and target in text:
            return n
    raise LookupError(f"{phrase!r} not found in {source_id}")


def num(x) -> str:
    if x is None or x == "":
        return ""
    if isinstance(x, float):
        return f"{x:g}"
    return str(x)


def req(standard_id: str, rid: str, *, grade_id: str = "", group: str, metric: str, label: str, limit: str,
        value=None, value_max=None, unit: str = "", original: str, condition: str = "", size_min=None,
        size_max=None, age=None, formula: str = "", amended_by: str = "", history: str = "", tm: str = "",
        source: str, page, clause: str, table: str = "", review: str = "", note: str = "") -> dict[str, str]:
    return {
        "id": rid, "standard_id": standard_id, "grade_id": grade_id, "group": group, "metric": metric,
        "metric_label": label, "limit_type": limit, "value": num(value), "value_max": num(value_max), "unit": unit,
        "original_text": original, "condition": condition, "size_min_mm": num(size_min), "size_max_mm": num(size_max),
        "age_h": num(age), "formula": formula, "amended_by": amended_by, "history": history, "test_method_id": tm,
        "source_id": source, "page": str(page), "clause": clause, "table": table, "review": review,
        "review_note": note,
    }


def write_folder(folder: str, tables: dict[str, list[dict[str, str]]], check: dict | None = None) -> Path:
    out = CSV / folder
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        if not rows:
            continue
        ids = [r.get("id") for r in rows if r.get("id")]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise ValueError(f"{folder}/{name}: duplicate ids {sorted(dupes)}")
        with (out / f"{name}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=TABLE_FIELDS[name])
            w.writeheader()
            w.writerows(rows)
    if check:
        (out / "_check.json").write_text(json.dumps(check, indent=2) + "\n")
    return out
