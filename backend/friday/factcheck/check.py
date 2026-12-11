"""Claim-by-claim fact check (D-26, D-82). Pure code; no model.

For every claim (verdict, explanation, steps):
  1. its cited ids must be lines in the assembled context ("cites unknown ids" otherwise);
  2. every number in it must appear in the evidence of its cited ids, unless the user typed that number;
  3. every unit next to a number must appear in that evidence (synonyms allowed: min/minutes, ₹/Rs, …);
  4. every IS number and S.O. number in it must appear in that evidence.
Evidence for an id = the context lines that carry [id]; for a record id, also its title and summary lines. A small
record (QCO entry, provision, order) backs its id with all its lines; a standard never does with its body, so citing
a standard does not make every number in it "evidence".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from friday.preprocess.crosscheck import find_number

ID_IN_LINE = re.compile(r"\[((?:req|prov|item|amd|tm|reg|law|ref|std|grade):[^\]]+)\]")
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
CODE = re.compile(r"\b(IS|S\.?\s?O\.?)\s*:?\s*(\d+)", re.I)
NUMBER = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\d])")
UNIT_AFTER = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(%|percent|per cent|mpa|n/mm2|n/mm²|mm|kg/m|kg|grams?|gm|g\b|ppt|"
    r"°c|min(?:ute)?s?|hours?|h\b|days?|months?|years?|weeks?|lakh|m²/kg|m2/kg|ratio)",
    re.I,
)
UNIT_BEFORE = re.compile(r"(₹|rs\.?|inr)\s*(\d+(?:[.,]\d+)?)", re.I)
SYNONYMS = [
    {"%", "percent", "per cent"},
    {"mpa", "n/mm2", "n/mm²"},
    {"g", "gram", "grams", "gm"},
    {"min", "minute", "minutes", "mins"},
    {"h", "hour", "hours"},
    {"day", "days"},
    {"month", "months"},
    {"year", "years"},
    {"week", "weeks"},
    {"₹", "rs", "rs.", "inr", "rupees"},
    {"m²/kg", "m2/kg"},
]


@dataclass
class ClaimCheck:
    section: str  # verdict | explanation | what_to_do
    text: str
    node_ids: list[str]
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def evidence_index(records) -> dict[str, str]:
    """id -> evidence text, from the assembled records (see module doc)."""
    ev: dict[str, list[str]] = {}
    for rec in records:
        # a small record (QCO entry, provision, order) is a few lines about one thing: all of it backs its id;
        # a standard's body is not evidence for the standard id (only its title and summary lines)
        small = rec.type != "standard"
        head = [rec.title] + [ln for ln in rec.lines if small or not ID_IN_LINE.search(ln)]
        ev.setdefault(rec.id, []).extend(head)
        for ln in rec.lines:
            for i in ID_IN_LINE.findall(ln):
                ev.setdefault(i, []).append(ln)
    return {k: "\n".join(v) for k, v in ev.items()}


def unit_ok(unit: str, evidence: str) -> bool:
    u = unit.lower().rstrip(".")
    group = next((g for g in SYNONYMS if u in g), {u})
    low = evidence.lower()
    return any(re.search(rf"(?<![a-z]){re.escape(x)}(?![a-z])", low) for x in group)


def check_claim(section: str, text: str, node_ids: list[str], evidence: dict[str, str], question: str) -> ClaimCheck:
    c = ClaimCheck(section, text, list(node_ids))
    unknown = [i for i in node_ids if i not in evidence]
    if unknown:
        c.errors.append(f"cites ids that are not in the context: {', '.join(unknown)}")
    ev = "\n".join(evidence.get(i, "") + " " + i for i in node_ids)
    codes = [(m.group(0), m.group(2)) for m in CODE.finditer(text)]
    for raw, digits in codes:
        if digits not in ev:
            c.errors.append(f"code '{raw.strip()}' is not in the cited lines")
    code_digits = {d for _, d in codes}
    # dates are checked whole ("2027-03-31"), then removed so their parts are not checked as numbers
    for date in ISO_DATE.findall(text):
        iso = "-".join(date)
        if iso not in ev and iso not in question:
            c.errors.append(f"date {iso} is not in the cited lines")
    text = ISO_DATE.sub(" ", text)
    for n in NUMBER.findall(text):
        if n in code_digits or find_number(n, question):
            continue
        if not node_ids:
            c.errors.append(f"number {n} has no cited source")
        elif not find_number(n, ev):
            c.errors.append(f"number {n} is not in the cited lines")
    if node_ids and not unknown:
        for n, unit in UNIT_AFTER.findall(text):
            if not find_number(n, question) and not unit_ok(unit, ev):
                c.errors.append(f"unit '{unit}' after {n} is not in the cited lines")
        for unit, n in UNIT_BEFORE.findall(text):
            if not unit_ok(unit, ev):
                c.errors.append(f"unit '{unit}' before {n} is not in the cited lines")
    return c


@dataclass
class FactCheck:
    claims: list[ClaimCheck]

    @property
    def verdict(self) -> ClaimCheck:
        return self.claims[0]

    @property
    def kept(self) -> list[ClaimCheck]:
        return [c for c in self.claims if c.ok]

    @property
    def removed(self) -> list[ClaimCheck]:
        return [c for c in self.claims if not c.ok]

    @property
    def cited_ids(self) -> list[str]:
        return list(dict.fromkeys(i for c in self.kept for i in c.node_ids))

    def errors(self) -> list[str]:
        return [f"{c.section}: '{c.text}': {'; '.join(c.errors)}" for c in self.removed]


def fact_check(answer, records, question: str) -> FactCheck:
    evidence = evidence_index(records)
    claims = [check_claim("verdict", answer.verdict.text, answer.verdict.node_ids, evidence, question)]
    claims += [check_claim("explanation", c.text, c.node_ids, evidence, question) for c in answer.explanation]
    claims += [check_claim("what_to_do", c.text, c.node_ids, evidence, question) for c in answer.what_to_do]
    return FactCheck(claims)
