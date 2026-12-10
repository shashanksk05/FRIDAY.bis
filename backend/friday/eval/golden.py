"""Check that the golden set is grounded in the dataset (D-21).

A wrong answer key would mark correct answers as failures, so before any run:
  * every expected record must exist and be a findable record (standard, regulation, provision, QCO entry);
  * every number in a key fact must appear in the expected records' data (error if not);
  * facts without numbers must share most of their content words with the records (warning if not).
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from friday.config.settings import REPO_ROOT
from friday.preprocess.crosscheck import find_number

GOLDEN = REPO_ROOT / "eval" / "golden.json"
RECORD_TABLES = ("standards", "regulations", "provisions", "regulation_items")
STOP = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "must",
    "only",
    "least",
    "most",
    "than",
    "more",
    "into",
    "this",
    "their",
    "have",
    "under",
    "your",
    "made",
}


def record_texts(tables: dict[str, list[dict[str, str]]]) -> dict[str, str]:
    """Everything an answer could draw on for each record, flattened to text."""
    text: dict[str, list[str]] = defaultdict(list)
    for name in RECORD_TABLES:
        for r in tables.get(name, []):
            text[r["id"]].append(" ".join(r.values()))
    for name in ("grades", "requirements", "test_methods", "amendments"):
        for r in tables.get(name, []):
            if r.get("standard_id"):
                text[r["standard_id"]].append(" ".join(r.values()))
    for r in tables.get("provisions", []):
        text[r["regulation_id"]].append(r["plain_rule"])
    for lk in tables.get("links", []):
        for end in (lk["from_id"], lk["to_id"]):
            text[end].append(" ".join(lk.values()))
    return {k: "\n".join(v) for k, v in text.items()}


def numbers(fact: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?", fact.replace(",", ""))


def words(fact: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z'-]{3,}", fact.lower()) if w not in STOP]


def check_golden(golden: dict, tables: dict[str, list[dict[str, str]]]) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    texts = record_texts(tables)
    records = {r["id"] for name in RECORD_TABLES for r in tables.get(name, [])}
    intents = set(golden["intents"])
    seen = set()
    for q in golden["questions"]:
        qid = q["id"]
        if qid in seen:
            errors.append(f"{qid}: duplicate id")
        seen.add(qid)
        if q["intent"] not in intents:
            errors.append(f"{qid}: unknown intent {q['intent']}")
        if q["match"] not in ("all", "any"):
            errors.append(f"{qid}: match must be all or any")
        in_scope = q["intent"] not in ("out_of_scope", "injection")
        if in_scope and not q["expect_records"]:
            errors.append(f"{qid}: in-scope question with no expected record")
        if not in_scope and (q["expect_records"] or q["key_facts"]):
            errors.append(f"{qid}: out-of-scope question should expect nothing")
        missing = [r for r in q["expect_records"] if r not in records]
        errors += [f"{qid}: expected record {r} does not exist" for r in missing]
        corpus = "\n".join(texts.get(r, "") for r in q["expect_records"])
        for fact in q["key_facts"]:
            if fact in q["must_not"]:
                errors.append(f"{qid}: '{fact}' is both a key fact and a must-not")
            nums = numbers(fact)
            bad = [n for n in nums if not find_number(n, corpus)]
            if bad:
                errors.append(f"{qid}: key fact '{fact}': {', '.join(bad)} not in the expected records")
            elif not nums:
                ws = words(fact)
                hit = [w for w in ws if w in corpus.lower()]
                if ws and len(hit) < (len(ws) + 1) // 2:
                    warnings.append(
                        f"{qid}: key fact '{fact}' shares few words with the records "
                        f"({len(hit)}/{len(ws)}); check the wording"
                    )
    return errors, warnings


def load_golden(path: Path = GOLDEN) -> dict:
    return json.loads(path.read_text())


def review_sheet(golden: dict) -> str:
    """Owner-facing view of the golden set: one block per question, tick boxes to approve (D-50 style)."""
    out = [
        f"# Golden question set — {golden['version']}",
        "",
        "Generated from `eval/golden.json` by `python -m friday.eval check`. Edit the JSON, not this file.",
        "For each question: is it worded like a real user? Is the answer key right and complete?",
        "",
    ]
    cat = None
    for q in golden["questions"]:
        if q["category"] != cat:
            cat = q["category"]
            out += [f"## {cat.title()}", ""]
        ctx = f" (follow-up to: “{q['context'][-1]}”)" if q.get("context") else ""
        out.append(f"- [ ] **{q['id']}** “{q['question']}”{ctx}")
        out.append(
            f"  - Intent: {q['intent']}"
            + (
                f" · Records ({q['match']}): " + ", ".join(f"`{r}`" for r in q["expect_records"])
                if q["expect_records"]
                else ""
            )
        )
        if q["key_facts"]:
            out.append("  - Must say: " + "; ".join(q["key_facts"]))
        if q["must_not"]:
            out.append("  - Must not say: " + "; ".join(q["must_not"]))
        if q.get("note"):
            out.append(f"  - Note: {q['note']}")
    return "\n".join(out) + "\n"
