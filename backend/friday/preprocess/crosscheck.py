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


def validate(
    tables: dict[str, list[dict[str, str]]], sources: set[str], known: dict[str, set[str]] | None = None
) -> list[str]:
    """Return a list of problems; empty means the folder is structurally sound.

    `known` holds IDs from the other folders, so a row may reference e.g. a test method defined elsewhere.
    Duplicates are only checked within this folder.
    """
    errors: list[str] = []
    ids: dict[str, set[str]] = {}
    for name in ID_TABLES:
        seen: set[str] = set()
        for row in tables.get(name, []):
            if row["id"] in seen:
                errors.append(f"{name}: duplicate id {row['id']}")
            seen.add(row["id"])
        ids[name] = seen
    for name, other in (known or {}).items():
        ids[name] = ids.get(name, set()) | other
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
    for row in tables.get("provisions", []):
        ref("provisions", row, "regulation_id", ids["regulations"])
        ref("provisions", row, "amended_by", ids["regulations"])
        if row.get("confidence") not in ("law", "guidance"):
            errors.append(f"provisions: {row['id']} confidence must be law or guidance")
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
            # OCR'd scans print the decimal point as a comma, a raised dot or an apostrophe ("2·5", "0'78")
            out.update(s.replace(".", sep) for sep in (",", "·", "'"))
    if v == 0.333:
        out.add("one-third")
    return sorted(out, key=len, reverse=True)


NUMBER_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
    12: "twelve",
    20: "twenty",
    30: "thirty",
    50: "fifty",
    60: "sixty",
    90: "ninety",
    2000: "two thousand",
}


def find_number(value: str, text: str) -> bool:
    for s in number_variants(value):
        if re.search(rf"(?<!\d)(?<!\d[.,·']){re.escape(s)}(?![\d])", text):
            return True
    word = NUMBER_WORDS.get(abs(float(value))) if float(value).is_integer() else None
    return bool(word and re.search(r"\b" + word.replace(" ", r"\s+") + r"\b", text, re.IGNORECASE))


@dataclass
class Check:
    row: dict[str, str]
    status: str  # found | nearby | not_found | text
    detail: str = ""
    compendium: str = ""  # found | missing | "" (not compared)


COMPARE_GROUPS = {"chemical", "physical", "composition"}


def compare(checks: list[Check], source_id: str, page_range: list[int], extracted: Path = EXTRACTED_DIR) -> None:
    """D-41 cross-check: does each chemical/physical/composition number also appear in a second source
    (the BIS compendium's pages for this standard)? Fills Check.compendium in place."""
    pages = load_pages(source_id, extracted)
    text = "\n".join(t for n, t in pages.items() if page_range[0] <= n <= page_range[1])
    for c in checks:
        r = c.row
        if r["limit_type"] == "text" or r["group"] not in COMPARE_GROUPS:
            continue
        values = [r["value"]] + ([r["value_max"]] if r["value_max"] else [])
        c.compendium = "found" if all(find_number(v, text) for v in values) else "missing"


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


def item_as_row(r: dict[str, str]) -> dict[str, str]:
    """A QCO Schedule entry in the shape the review sheet uses; value = IS number digits, value_max = first HS code."""
    return {
        "id": r["id"],
        "subject": f"Sl. {r['serial']}" + (f" · {r['is_number']}" if r["is_number"] else ""),
        "grade_id": "",
        "group": "regulation_item",
        "metric_label": r["product"],
        "limit_type": "text",
        "value": "",
        "value_max": "",
        "unit": "",
        "condition": "; ".join(x for x in (r["exclusions"], r["in_force_text"]) if x),
        "original_text": r["product"],
        "formula": "",
        "history": "",
        "source_id": r["source_id"],
        "page": r["page"],
        "clause": f"Schedule 1, Sl. {r['serial']}" if r["is_number"] else f"Listed item {r['serial']}",
        "table": "",
        "review": r.get("review", ""),
        "review_note": r.get("review_note", ""),
        "_numbers": " ".join(re.findall(r"\d+", r["is_number"])[:1] + r["hs_codes"].split()[:1]),
    }


def provision_as_row(r: dict[str, str]) -> dict[str, str]:
    return {
        "id": r["id"],
        "subject": r["topic"],
        "grade_id": "",
        "group": "provision",
        "metric_label": r["plain_rule"],
        "limit_type": "exact" if r["value"] else "text",
        "value": r["value"],
        "value_max": "",
        "unit": r["unit"],
        "condition": r["condition"],
        "original_text": r["original_text"],
        "formula": "",
        "history": r["history"],
        "source_id": r["source_id"],
        "page": r["page"],
        "clause": r["clause"],
        "table": "",
        "review": r.get("review", ""),
        "review_note": "; ".join(
            x
            for x in (f"Confidence: {r['confidence']}" if r["confidence"] != "law" else "", r.get("review_note", ""))
            if x
        ),
    }


def verify_items(items: list[dict[str, str]], extracted: Path = EXTRACTED_DIR) -> list[Check]:
    """For regulation items: the IS number and first HS code must be on the cited page (or the next one)."""
    cache: dict[str, dict[int, str]] = {}
    out = []
    for r in items:
        row = item_as_row(r)
        if not row["_numbers"]:  # e.g. a named cement variety with no IS number or HS code to look for
            out.append(Check(row, "text"))
            continue
        pages = cache.setdefault(row["source_id"], load_pages(row["source_id"], extracted))
        page = int(row["page"])
        text = pages.get(page, "") + "\n" + pages.get(page + 1, "")
        missing = [n for n in row["_numbers"].split() if n not in text]
        out.append(
            Check(
                row,
                "found" if not missing else "not_found",
                f"{', '.join(missing)} not on page {page} or {page + 1}" if missing else "",
            )
        )
    return out


def _describe(row: dict[str, str]) -> str:
    if row["group"] == "regulation_item":
        cond = f" — {row['condition']}" if row["condition"] else ""
        return f"**{row['subject']}: {row['metric_label']}**{cond}"
    grade = (
        row["grade_id"].rsplit(":", 1)[-1].replace("Fe", "Fe ") if row["grade_id"] else row.get("subject", "All grades")
    )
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
    flagged = [
        c
        for c in checks
        if c.status in ("not_found", "nearby") or c.row["review"] == "flagged" or c.compendium == "missing"
    ]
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
        comp = "Number not found in the compendium's section for this standard" if c.compendium == "missing" else ""
        why = [x for x in (c.detail, comp, r["review_note"]) if x]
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
        f"- Compendium cross-check (D-41): {sum(c.compendium == 'found' for c in checks)} found, "
        f"{sum(c.compendium == 'missing' for c in checks)} missing"
        + ("" if any(c.compendium for c in checks) else " (not compared for this folder)"),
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
    known: dict[str, set[str]] = {}
    for other in sorted(p for p in folder.parent.iterdir() if p.is_dir() and p != folder):
        for name, rows in read_folder(other).items():
            known.setdefault(name, set()).update(r["id"] for r in rows if r.get("id"))
    errors = validate(tables, known_sources(), known)
    checks = verify(tables.get("requirements", []))
    checks += verify([provision_as_row(r) for r in tables.get("provisions", [])])
    checks += verify_items(tables.get("regulation_items", []))
    spec = folder / "_check.json"
    if spec.exists():
        cmp = json.loads(spec.read_text())["compare"]
        compare(checks, cmp["source"], cmp["pages"])
    review_dir.mkdir(parents=True, exist_ok=True)
    out = review_dir / f"{folder.name}.md"
    out.write_text(review_sheet(folder.name, checks, errors))
    return errors, checks, out
