"""Dataset step 7: build the searchable parts (D-10, D-11, D-54, D-64–D-66).

A *record* is what an answer is built from; *parts* are small texts used only to find records:
  standard     -> summary, one sentence per requirement (D-64 template), one part per clause of its source
                  text (D-65: built locally from data/extracted, written to git-ignored data/build/)
  regulation   -> its summary
  provision    -> its plain rule (+ condition)
  QCO entry    -> product, standard, exclusions, start date and any deferral

Each function is pure over the loaded tables, so parts can be rebuilt and inspected one record at a time.
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from friday.config.settings import REPO_ROOT
from friday.preprocess.crosscheck import CSV_DIR

BUILD_DIR = REPO_ROOT / "data" / "build"
EXTRACTED_DIR = REPO_ROOT / "data" / "extracted"

CLAUSE_START = re.compile(r"^([1-9]\d?(?:\.\d{1,2}){0,3})\s+[A-Za-z(]")
SKIP_PAGE = re.compile(r"COMMITTEE COMPOSITION|Organization\s+Representative|BIS is a statutory institution")
MIN_CLAUSE, MAX_CLAUSE = 200, 1500


@dataclass(frozen=True)
class Part:
    id: str
    record_id: str
    record_type: str  # standard | regulation | provision | regulation_item
    kind: str  # summary | requirement | clause | provision | item
    text: str
    source_id: str = ""
    page: str = ""


def load_tables(csv_dir: Path = CSV_DIR) -> dict[str, list[dict[str, str]]]:
    """All folders merged per table (the loader's view, D-06)."""
    tables: dict[str, list[dict[str, str]]] = defaultdict(list)
    for folder in sorted(p for p in csv_dir.iterdir() if p.is_dir()):
        for path in sorted(folder.glob("*.csv")):
            with path.open(newline="") as f:
                tables[path.stem].extend(csv.DictReader(f))
    return dict(tables)


def standard_label(s: dict[str, str]) -> str:
    part = f" (Part {s['part']})" if s.get("part") else ""
    return f"{s['is_number']}{part}:{s['year']}"


def requirement_sentence(r: dict[str, str], std_label: str, plain: str, grade_code: str) -> str:
    """D-64: one sentence from the row, e.g. 'IS 1786:2008 (TMT bars) Fe 500D — Yield strength: at least 500 MPa.'"""
    who = f"{std_label} ({plain})" + (f" {grade_code}" if grade_code else "")
    lt, v, vmax, unit = r["limit_type"], r["value"], r["value_max"], r["unit"]
    unit_sp = f" {unit}" if unit else ""
    amount = {
        "min": f"at least {v}{unit_sp}",
        "max": f"at most {v}{unit_sp}",
        "exact": f"{v}{unit_sp}",
        "range": f"{v} to {vmax}{unit_sp}",
    }.get(lt)
    body = f"{r['metric_label']}: {amount}" if amount else f"{r['metric_label']}: {r['original_text']}"
    cond = f" ({r['condition']})" if r.get("condition") else ""
    return f"{who} — {body}{cond}."


def split_clauses(text: str) -> list[tuple[str, str]]:
    """Split page text at clause-number lines ('7.2.1 Text...'); returns (clause number or '', text)."""
    chunks: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        m = CLAUSE_START.match(line.strip())
        if m:
            chunks.append((m.group(1), []))
        chunks[-1][1].append(line)
    out = [(num, " ".join(" ".join(lines).split())) for num, lines in chunks]
    return [(n, t) for n, t in out if t]


def merge_and_cap(chunks: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Join tiny chunks to the next one; cut long ones at sentence ends near MAX_CLAUSE."""
    merged: list[tuple[str, str]] = []
    carry_num, carry = "", ""
    for num, text in chunks:
        if carry:
            num, text = carry_num or num, f"{carry} {text}"
        if len(text) < MIN_CLAUSE:
            carry_num, carry = num, text
            continue
        carry_num, carry = "", ""
        while len(text) > MAX_CLAUSE:
            cut = text.rfind(". ", 0, MAX_CLAUSE)
            cut = cut + 1 if cut > MIN_CLAUSE else MAX_CLAUSE
            merged.append((num, text[:cut].strip()))
            text = text[cut:].strip()
        merged.append((num, text))
    if carry:
        merged.append((carry_num, carry))
    return merged


def clause_parts(record_id: str, label: str, source_ids: list[str], extracted: Path) -> list[Part]:
    parts = []
    for src in source_ids:
        path = extracted / (src.removeprefix("src:") + ".jsonl")
        if not path.exists():
            continue
        for line in path.open():
            p = json.loads(line)
            if p["quality"] == "empty" or SKIP_PAGE.search(p["text"]):
                continue
            for i, (num, text) in enumerate(merge_and_cap(split_clauses(p["text"]))):
                where = f"clause {num}" if num else "text"
                parts.append(
                    Part(
                        f"part:{record_id}:{src.removeprefix('src:')}:p{p['page']}:{i}",
                        record_id,
                        "standard",
                        "clause",
                        f"{label} {where}: {text}",
                        src,
                        str(p["page"]),
                    )
                )
    return parts


def build_parts(
    tables: dict[str, list[dict[str, str]]], extracted: Path = EXTRACTED_DIR, with_clauses: bool = True
) -> list[Part]:
    parts: list[Part] = []
    grades = {g["id"]: g for g in tables.get("grades", [])}
    amend_sources = defaultdict(list)
    for a in tables.get("amendments", []):
        amend_sources[a["standard_id"]].append(a["source_id"])
    reqs = defaultdict(list)
    for r in tables.get("requirements", []):
        reqs[r["standard_id"]].append(r)

    for s in tables.get("standards", []):
        sid, label = s["id"], standard_label(s)
        std_grades = [g["code"] for g in grades.values() if g["standard_id"] == sid]
        summary = f"{label} — {s['title']}. {s['plain_name']}. {s['summary']}"
        if std_grades:
            summary += f" Grades: {', '.join(std_grades)}."
        parts.append(Part(f"part:{sid}:summary", sid, "standard", "summary", summary, s["source_id"]))
        for r in reqs.get(sid, []):
            code = grades.get(r["grade_id"], {}).get("code", "")
            parts.append(
                Part(
                    f"part:{r['id']}",
                    sid,
                    "standard",
                    "requirement",
                    requirement_sentence(r, label, s["plain_name"], code),
                    r["source_id"],
                    r["page"],
                )
            )
        if with_clauses and s.get("status") == "current":
            sources = [s["source_id"]] + sorted(set(amend_sources.get(sid, [])) - {s["source_id"]})
            parts += clause_parts(sid, label, sources, extracted)

    standards = {s["id"]: s for s in tables.get("standards", [])}
    regs = {r["id"]: r for r in tables.get("regulations", [])}
    for r in regs.values():
        parts.append(
            Part(
                f"part:{r['id']}:summary",
                r["id"],
                "regulation",
                "summary",
                f"{r['title']} ({r['number']}). {r['summary']}".strip(),
                r["source_id"],
            )
        )
    for p in tables.get("provisions", []):
        reg = regs.get(p["regulation_id"], {})
        cond = f" ({p['condition']})" if p["condition"] else ""
        guidance = " [BIS guidance, not law]" if p["confidence"] == "guidance" else ""
        parts.append(
            Part(
                f"part:{p['id']}",
                p["id"],
                "provision",
                "provision",
                f"{p['topic']} — {p['plain_rule']}{cond} Source: {reg.get('title', '')}, {p['clause']}.{guidance}",
                p["source_id"],
                p["page"],
            )
        )

    deferrals = defaultdict(list)
    for link in tables.get("links", []):
        if link["rel"] == "DEFERS":
            deferrals[link["to_id"]].append(link)
    for it in tables.get("regulation_items", []):
        reg = regs.get(it["regulation_id"], {})
        text = f"{reg.get('title', '')} entry {it['serial']}: {it['is_number']} {it['product']}".strip()
        if it["exclusions"]:
            text += f" ({it['exclusions']})"
        text += f". ISI mark compulsory from {it['in_force_from'] or it['in_force_text']}."
        std = standards.get(it["standard_ref"])
        if std:  # everyday words for the product, e.g. "beams, angles, channels, plates"
            text += f" Standard: {standard_label(std)}, {std['plain_name'].rstrip('., ')}."
        for d in deferrals.get(it["id"], []):
            order = regs.get(d["from_id"], {}).get("number", d["from_id"])
            text += f" Not enforced from {d['valid_from']} until {d['valid_until']} ({order})."
        parts.append(Part(f"part:{it['id']}", it["id"], "regulation_item", "item", text, it["source_id"], it["page"]))
    return parts


def check_parts(parts: list[Part], tables: dict[str, list[dict[str, str]]]) -> list[str]:
    errors = []
    seen: set[str] = set()
    for p in parts:
        if p.id in seen:
            errors.append(f"duplicate part id {p.id}")
        seen.add(p.id)
        if not p.text.strip():
            errors.append(f"empty part {p.id}")
    records = {
        r["id"] for name in ("standards", "regulations", "provisions", "regulation_items") for r in tables.get(name, [])
    }
    errors += [f"part {p.id} points to unknown record {p.record_id}" for p in parts if p.record_id not in records]
    have_summary = {p.record_id for p in parts if p.kind in ("summary", "provision", "item")}
    errors += [f"record {r} has no summary part" for r in sorted(records - have_summary)]
    return errors


def write_parts(parts: list[Part], out_dir: Path = BUILD_DIR) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "parts.jsonl"
    with out.open("w") as f:
        for p in parts:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
    return out
