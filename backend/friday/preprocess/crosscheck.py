"""Dataset step 6 (D-49, D-50): check transcribed rows against their sources and build the owner's review sheet.

Two checks, each usable on its own:
  validate()  structure: unique IDs, references that resolve, sane numbers and ranges.
  verify()    every number in requirements.csv appears on the cited page of the extracted text.
"""

from __future__ import annotations

import csv
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path

from friday.config.settings import REPO_ROOT
from friday.preprocess.intake import EXTRACTED_DIR, MANIFEST_CSV, read_manifest

CSV_DIR = REPO_ROOT / "data" / "csv"
REVIEW_DIR = REPO_ROOT / "data" / "review"

LIMIT_TYPES = {"min", "max", "range", "exact", "text"}
ID_TABLES = ("standards", "grades", "requirements", "test_methods", "amendments", "regulations", "regulation_items")
SAMPLE_SHARE = 0.10


def read_folder(folder: Path) -> dict[str, list[dict[str, str]]]:
    tables = {}
    for path in sorted(folder.glob("*.csv")):
        with path.open(newline="") as f:
            tables[path.stem] = list(csv.DictReader(f))
    return tables


def known_sources(manifest: Path = MANIFEST_CSV) -> set[str]:
    return {"src:" + Path(r["file"]).stem for r in read_manifest(manifest)}


def _float(x: str) -> float | None:
    try:
        return float(x)
    except ValueError:
        return None


def validate(tables: dict[str, list[dict[str, str]]], sources: set[str]) -> list[str]:
    """Return a list of problems; empty means the folder is structurally sound."""
    errors: list[str] = []
    ids: dict[str, set[str]] = {}
    for name in ID_TABLES:
        seen: set[str] = set()
        for row in tables.get(name, []):
            if row["id"] in seen:
                errors.append(f"{name}: duplicate id {row['id']}")
            seen.add(row["id"])
        ids[name] = seen
    all_ids = set().union(*ids.values())

    def ref(table: str, row: dict[str, str], col: str, target: set[str]) -> None:
        val = row.get(col, "")
        if val and val not in target:
            errors.append(f"{table}: {row.get('id') or row.get('from_id')} -> {col}={val} does not exist")

    for name, rows in tables.items():
        for row in rows:
            ref(name, row, "source_id", sources)
            ref(name, row, "standard_id", ids["standards"])
    for row in tables.get("grades", []):
        ref("grades", row, "added_by", ids["amendments"])
    for row in tables.get("regulation_items", []):
        ref("regulation_items", row, "regulation_id", ids["regulations"])
        ref("regulation_items", row, "standard_ref", ids["standards"])
    for row in tables.get("links", []):
        ref("links", row, "from_id", all_ids)
        ref("links", row, "to_id", all_ids)
    for row in tables.get("requirements", []):
        rid = row["id"]
        ref("requirements", row, "grade_id", ids["grades"])
        ref("requirements", row, "test_method_id", ids["test_methods"])
        ref("requirements", row, "amended_by", ids["amendments"])
        if not row["source_id"] or not row["page"]:
            errors.append(f"requirements: {rid} has no citation")
        lt = row["limit_type"]
        if lt not in LIMIT_TYPES:
            errors.append(f"requirements: {rid} limit_type {lt!r}")
            continue
        if lt == "text":
            continue
        v, vmax = _float(row["value"]), _float(row["value_max"]) if row["value_max"] else None
        if v is None:
            errors.append(f"requirements: {rid} value {row['value']!r} is not a number")
        if not row["unit"]:
            errors.append(f"requirements: {rid} has no unit")
        if lt == "range" and (vmax is None or v is None or vmax < v):
            errors.append(f"requirements: {rid} range needs value <= value_max")
        lo, hi = _float(row["size_min_mm"] or "nan"), _float(row["size_max_mm"] or "nan")
        if lo is not None and hi is not None and lo == lo and hi == hi and lo > hi:
            errors.append(f"requirements: {rid} size_min_mm > size_max_mm")
    return errors


def number_variants(value: str) -> list[str]:
    """Ways a number may be printed: 0.3 -> 0.3, 0.30, 0.300; 1018.3 -> '1 018.3'; OCR comma decimals."""
    v = abs(float(value))
    out = {f"{v:g}"}
    for dp in range(0, 4):
        s = f"{v:.{dp}f}"
        if float(s) == v:
            out.add(s)
    for s in list(out):
        whole, _, frac = s.partition(".")
        if len(whole) >= 4:
            spaced = f"{whole[:-3]} {whole[-3:]}" + (f".{frac}" if frac else "")
            out.add(spaced)
        if "." in s:
            out.add(s.replace(".", ","))
    if v == 0.333:
        out.add("one-third")
    return sorted(out, key=len, reverse=True)


def find_number(value: str, text: str) -> bool:
    for s in number_variants(value):
        if re.search(rf"(?<![\d.,]){re.escape(s)}(?![\d])", text):
            return True
    return False


@dataclass
class Check:
    row: dict[str, str]
    status: str  # found | nearby | not_found | text
    detail: str = ""


def load_pages(source_id: str, extracted: Path = EXTRACTED_DIR) -> dict[int, str]:
    path = extracted / (source_id.removeprefix("src:") + ".jsonl")
    if not path.exists():
        return {}
    pages = {}
    for line in path.open():
        p = json.loads(line)
        pages[p["page"]] = p["text"]
    return pages


def verify(requirements: list[dict[str, str]], extracted: Path = EXTRACTED_DIR) -> list[Check]:
    cache: dict[str, dict[int, str]] = {}
    checks = []
    for row in requirements:
        if row["limit_type"] == "text":
            checks.append(Check(row, "text"))
            continue
        pages = cache.setdefault(row["source_id"], load_pages(row["source_id"], extracted))
        page = int(row["page"]) if row["page"].isdigit() else 0
        values = [row["value"]] + ([row["value_max"]] if row["value_max"] else [])
        missing = [v for v in values if not find_number(v, pages.get(page, ""))]
        if not missing:
            checks.append(Check(row, "found"))
            continue
        near = [p for p in (page - 1, page + 1) if all(find_number(v, pages.get(p, "")) for v in missing)]
        if near:
            checks.append(Check(row, "nearby", f"found on page {near[0]}, cited page {page}"))
        else:
            checks.append(Check(row, "not_found", f"{', '.join(missing)} not in the extracted text of page {page}"))
    return checks


def _describe(row: dict[str, str]) -> str:
    grade = row["grade_id"].rsplit(":", 1)[-1].replace("Fe", "Fe ") if row["grade_id"] else "All grades"
    lt, v, vmax, unit = row["limit_type"], row["value"], row["value_max"], row["unit"]
    amount = {
        "min": f"at least {v} {unit}",
        "max": f"at most {v} {unit}",
        "exact": f"{v} {unit}",
        "range": f"{v} to {vmax} {unit}",
        "text": "(text)",
    }[lt]
    cond = f" — {row['condition']}" if row["condition"] else ""
    return f"**{grade} · {row['metric_label']}: {amount}**{cond}"


def review_sheet(name: str, checks: list[Check], errors: list[str]) -> str:
    flagged = [c for c in checks if c.status in ("not_found", "nearby") or c.row["review"] == "flagged"]
    flagged_ids = {c.row["id"] for c in flagged}
    rest = [c for c in checks if c.row["id"] not in flagged_ids]
    k = max(1, round(len(checks) * SAMPLE_SHARE))
    sample = random.Random(name).sample(rest, min(k, len(rest)))
    counts = {s: sum(1 for c in checks if c.status == s) for s in ("found", "nearby", "not_found", "text")}

    def item(c: Check) -> str:
        r = c.row
        lines = [
            f"- [ ] {_describe(r)}",
            f"  - Source: `{r['source_id'].removeprefix('src:')}` page {r['page']}, clause {r['clause']}"
            + (f", {r['table']}" if r["table"] else ""),
            f"  - Source wording: “{r['original_text']}”",
        ]
        if r["formula"]:
            lines.append(f"  - Formula: `{r['formula']}`")
        if r["history"]:
            lines.append(f"  - Earlier value: {r['history']}")
        why = [x for x in (c.detail, r["review_note"]) if x]
        if why:
            lines.append(f"  - Note: {'. '.join(x.rstrip('.') for x in why)}.")
        lines.append(f"  - Row: `{r['id']}`")
        return "\n".join(lines)

    out = [
        f"# Review sheet: {name}",
        "",
        "Generated by `python -m friday.preprocess check`. Tick each row that matches the source; "
        "write corrections next to any that don't (D-50).",
        "",
        f"- Rows: {len(checks)} · number found on the cited page: {counts['found']} · on a neighbouring page: "
        f"{counts['nearby']} · not found: {counts['not_found']} · text rows: {counts['text']}",
        f"- Structural problems: {len(errors)}",
        "",
    ]
    if errors:
        out += ["## Structural problems", ""] + [f"- {e}" for e in errors] + [""]
    out += [
        f"## 1. Flagged rows ({len(flagged)})",
        "",
        "Rows whose number the script could not find on the cited page, or that Claude flagged.",
        "",
    ]
    out += [item(c) for c in flagged] + [""]
    out += [f"## 2. Random sample ({len(sample)} of the remaining {len(rest)})", ""]
    out += [item(c) for c in sorted(sample, key=lambda c: c.row["id"])] + [""]
    return "\n".join(out)


def check_folder(folder: Path, review_dir: Path = REVIEW_DIR) -> tuple[list[str], list[Check], Path]:
    tables = read_folder(folder)
    errors = validate(tables, known_sources())
    checks = verify(tables.get("requirements", []))
    review_dir.mkdir(parents=True, exist_ok=True)
    out = review_dir / f"{folder.name}.md"
    out.write_text(review_sheet(folder.name, checks, errors))
    return errors, checks, out
