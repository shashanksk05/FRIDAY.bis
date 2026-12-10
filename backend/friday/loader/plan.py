"""Dataset step 8, part 1: turn the CSVs and parts into a graph plan, with no database (D-06, D-07, D-10).

The plan is the exact set of nodes and relationships the loader will write. Building it validates everything
across all folders at once: unique IDs, every reference and link endpoint resolving, every node citing a known
source. Links implied by reference columns are derived here (docs/08-schema.md §3b), never typed by hand.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from friday.preprocess.crosscheck import known_sources, validate
from friday.preprocess.intake import MANIFEST_CSV, read_manifest
from friday.preprocess.parts import Part, build_parts, check_parts, load_tables

LABELS = {
    "standards": "Standard",
    "grades": "Grade",
    "requirements": "Requirement",
    "test_methods": "TestMethod",
    "amendments": "Amendment",
    "regulations": "Regulation",
    "regulation_items": "RegulationItem",
    "provisions": "Provision",
    "districts": "District",
}
NUMERIC = {"value", "value_max", "size_min_mm", "size_max_mm", "age_h", "pages", "bytes"}


@dataclass
class Plan:
    nodes: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))  # label -> property maps
    rels: list[tuple[str, str, str, dict]] = field(default_factory=list)  # (type, from id, to id, properties)
    label_of: dict[str, str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def add_node(self, label: str, props: dict) -> None:
        nid = props["id"]
        if nid in self.label_of:
            self.errors.append(f"duplicate id {nid} ({self.label_of[nid]} and {label})")
            return
        self.label_of[nid] = label
        self.nodes[label].append(props)

    def link(self, rel: str, a: str, b: str, **props) -> None:
        if a and b:
            self.rels.append((rel, a, b, {k: v for k, v in props.items() if v not in ("", None)}))

    def summary(self) -> tuple[Counter, Counter]:
        return Counter({k: len(v) for k, v in self.nodes.items()}), Counter(r[0] for r in self.rels)


def clean(row: dict[str, str]) -> dict:
    """CSV strings -> node properties: empty becomes absent, numeric columns become floats."""
    out = {}
    for k, v in row.items():
        if v in ("", None):
            continue
        if k in NUMERIC:
            try:
                out[k] = float(v)
                continue
            except ValueError:
                pass
        out[k] = v
    return out


def build_plan(tables: dict[str, list[dict[str, str]]], parts: list[Part], manifest: Path = MANIFEST_CSV) -> Plan:
    plan = Plan()
    sources = known_sources(manifest)
    plan.errors += validate(tables, sources)
    plan.errors += check_parts(parts, tables)

    for r in read_manifest(manifest):
        sid = "src:" + Path(r["file"]).stem
        plan.add_node(
            "Source",
            clean(
                {
                    "id": sid,
                    "file": r["file"],
                    "category": r["category"],
                    "kind": r["kind"],
                    "status": r["status"],
                    "pages": r["pages"],
                    "sha256": r["sha256"],
                }
            ),
        )
    for table, label in LABELS.items():
        for row in tables.get(table, []):
            plan.add_node(label, clean(row))
    for p in parts:
        plan.add_node(
            "Part",
            clean(
                {
                    "id": p.id,
                    "record_id": p.record_id,
                    "record_type": p.record_type,
                    "kind": p.kind,
                    "text": p.text,
                    "source_id": p.source_id,
                    "page": p.page,
                }
            ),
        )

    # derived links (reference columns -> relationships)
    for g in tables.get("grades", []):
        plan.link("HAS_GRADE", g["standard_id"], g["id"])
        plan.link("ADDS_GRADE", g.get("added_by", ""), g["id"])
    for r in tables.get("requirements", []):
        plan.link("HAS_REQUIREMENT", r["grade_id"] or r["standard_id"], r["id"])
        plan.link("BELONGS_TO", r["id"], r["standard_id"])
        plan.link("TESTED_BY", r["id"], r["test_method_id"])
        plan.link("AMENDED_BY", r["id"], r["amended_by"])
    for t in tables.get("test_methods", []):
        plan.link("HAS_TEST_METHOD", t["standard_id"], t["id"])
    for a in tables.get("amendments", []):
        plan.link("AMENDS", a["id"], a["standard_id"])
    for it in tables.get("regulation_items", []):
        plan.link("ITEM_OF", it["id"], it["regulation_id"])
        plan.link("COVERED_BY", it["standard_ref"], it["id"])
    for p in tables.get("provisions", []):
        plan.link("HAS_PROVISION", p["regulation_id"], p["id"])
        plan.link("AMENDED_BY", p["id"], p["amended_by"])
    for d in tables.get("districts", []):
        plan.link("LISTED_IN", d["id"], d["regulation_id"])
    for table in LABELS:
        for row in tables.get(table, []):
            plan.link("CITES", row["id"], row.get("source_id", ""), page=row.get("page", ""))
    for p in parts:
        plan.link("PART_OF", p.id, p.record_id)
    # hand-written links (links.csv)
    for lk in tables.get("links", []):
        plan.link(
            lk["rel"],
            lk["from_id"],
            lk["to_id"],
            valid_from=lk["valid_from"],
            valid_until=lk["valid_until"],
            source_id=lk["source_id"],
            clause=lk["clause"],
            note=lk["note"],
        )

    seen = set()
    for rel, a, b, _ in plan.rels:
        for end in (a, b):
            if end not in plan.label_of:
                plan.errors.append(f"{rel} {a} -> {b}: {end} does not exist")
        key = (rel, a, b)
        if key in seen and rel != "DEFERS":
            plan.errors.append(f"duplicate relationship {rel} {a} -> {b}")
        seen.add(key)
    return plan


def plan_from_disk(with_clauses: bool = True) -> Plan:
    tables = load_tables()
    return build_plan(tables, build_parts(tables, with_clauses=with_clauses))
