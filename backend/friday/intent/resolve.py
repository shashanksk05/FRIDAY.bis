"""Map the intent's names (IS numbers, products, grades) to graph IDs, in code (D-14).

Deterministic and testable: "TMT" -> std:IS-1786-2008, "Fe500D" -> grade:IS-1786-2008:Fe500D, "22 carat" -> 22 K.
Current editions win over superseded ones.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# product words -> IS number (checked as whole words in the intent's product/topic text)
PRODUCT_ALIASES = {
    "IS 1786": ["tmt", "rebar", "rebars", "sariya", "saria", "reinforcement bar", "deformed bar", "fe 500", "fe500"],
    "IS 2062": [
        "structural steel",
        "beam",
        "beams",
        "angle",
        "angles",
        "channel",
        "channels",
        "steel plate",
        "plates",
        "joist",
    ],
    "IS 432": ["plain bar", "plain bars", "mild steel bar", "mild steel bars", "ms bar", "round bar"],
    "IS 269": ["opc", "ordinary portland"],
    "IS 1489": ["ppc", "pozzolana", "fly ash cement"],
    "IS 455": ["psc", "slag cement", "portland slag"],
    "IS 8042": ["white cement"],
    "IS 12330": ["sulphate resisting", "src", "sulfate resisting"],
    "IS 16415": ["composite cement"],
    "IS 18189": ["lc3", "calcined clay", "limestone calcined"],
    "IS 1417": ["gold", "hallmark", "hallmarked", "huid", "jewellery", "jewelry", "karat", "carat", "bullion"],
    "IS 4031": ["soundness test", "setting time test", "compressive strength test", "cement test"],
}


QUALITY_SUFFIXES = {"a", "br", "b0", "bo", "c", "cu", "acu", "brcu", "b0cu", "ccu"}  # IS 2062 qualities (+ Cu)


def norm(s: str) -> str:
    """'Fe 500 D' -> 'fe500d'; '22 carat' / '22 kt' -> '22k'."""
    s = s.lower().replace("carat", "k").replace("karat", "k").replace("kt", "k")
    return re.sub(r"[^a-z0-9]", "", s)


@dataclass
class GraphIndex:
    standards: dict[str, dict] = field(default_factory=dict)  # id -> {is_number, part, status}
    grades: dict[str, dict] = field(default_factory=dict)  # id -> {code, standard_id}

    @classmethod
    def from_rows(cls, standards: list[dict], grades: list[dict]) -> GraphIndex:
        return cls({s["id"]: s for s in standards}, {g["id"]: g for g in grades})

    @classmethod
    def from_neo4j(cls, session) -> GraphIndex:
        stds = [
            dict(r)
            for r in session.run(
                "MATCH (s:Standard) RETURN s.id AS id, s.is_number AS is_number, s.part AS part, s.status AS status"
            )
        ]
        grs = [
            dict(r)
            for r in session.run("MATCH (g:Grade) RETURN g.id AS id, g.code AS code, g.standard_id AS standard_id")
        ]
        return cls.from_rows(stds, grs)

    def standards_for(self, is_number: str) -> list[str]:
        """'IS 1786' or 'IS 2062 (Part 1)' -> current standard ids (all parts if no part given)."""
        m = re.match(r"\s*IS\s*:?\s*(\d+)(?:\s*\(\s*part\s*(\d+)\s*\))?", is_number, re.I)
        if not m:
            return []
        num, part = f"IS {m.group(1)}", m.group(2) or ""
        hits = [
            sid
            for sid, s in self.standards.items()
            if s.get("is_number") == num and (not part or (s.get("part") or "") == part)
        ]
        current = [sid for sid in hits if self.standards[sid].get("status") == "current"]
        return sorted(current or hits)


@dataclass
class Resolved:
    standard_ids: list[str] = field(default_factory=list)
    grade_ids: list[str] = field(default_factory=list)
    unmatched_grades: list[str] = field(default_factory=list)


def typed_by_user(is_number: str, question: str) -> bool:
    """An IS number counts only if the user typed it ('IS 1786', 'is1786', '1786'): never Gemini's own guess."""
    m = re.search(r"\d+", is_number)
    return bool(m) and re.search(rf"(?<!\d){m.group(0)}(?!\d)", question) is not None


def resolve(intent, index: GraphIndex, question: str | None = None) -> Resolved:
    """question: the user's text; when given, IS numbers the user did not type are ignored (they come from the
    model's memory). Products still map to standards through PRODUCT_ALIASES, which is data, not model memory."""
    out = Resolved()
    is_numbers = [n for n in intent.is_numbers if question is None or typed_by_user(n, question)]
    words = f" {intent.product} {intent.topic} {' '.join(intent.grades)} ".lower()
    for isnum, aliases in PRODUCT_ALIASES.items():
        if any(re.search(rf"(?<![a-z0-9]){re.escape(a)}(?![a-z0-9])", words) for a in aliases):
            is_numbers.append(isnum)
    for isnum in is_numbers:
        for sid in index.standards_for(isnum):
            if sid not in out.standard_ids:
                out.standard_ids.append(sid)
    for written in intent.grades:
        key = norm(written)
        cands = [gid for gid, g in index.grades.items() if norm(g["code"]) == key]
        if not cands:  # "E 250 BR", "E 350 Cu": grade + IS 2062 quality suffix (never "Fe 600S" -> Fe 600)
            cands = [
                gid
                for gid, g in index.grades.items()
                if key.startswith(norm(g["code"])) and key[len(norm(g["code"])) :] in QUALITY_SUFFIXES
            ]
        if out.standard_ids:  # prefer grades of the standards already identified
            cands = [g for g in cands if index.grades[g]["standard_id"] in out.standard_ids] or cands
        if cands:
            out.grade_ids += [g for g in cands if g not in out.grade_ids]
            for g in cands:
                sid = index.grades[g]["standard_id"]
                if sid not in out.standard_ids:
                    out.standard_ids.append(sid)
        else:
            # a product name in the grade list ("PPC", "TMT") is a product, not an unknown grade
            alias_hits = [isnum for isnum, aliases in PRODUCT_ALIASES.items() if key in {norm(x) for x in aliases}]
            if alias_hits:
                for isnum in alias_hits:
                    out.standard_ids += [sid for sid in index.standards_for(isnum) if sid not in out.standard_ids]
            else:
                out.unmatched_grades.append(written)
    return out
