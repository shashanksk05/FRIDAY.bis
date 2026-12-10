"""One fixed, parameterised Cypher template per intent (D-14, D-72). No generated Cypher, ever.

Each template returns rows of {record_id, row_id, kind, data}: record_id lets the pipeline merge with vector
search (D-73), row_id is the exact node used (for the fact check, D-26).
"""

from __future__ import annotations

REQUIREMENTS = """
MATCH (r:Requirement)
WHERE r.grade_id IN $grade_ids
   OR (size($grade_ids) = 0 AND r.standard_id IN $standard_ids)
   OR (r.standard_id IN $standard_ids AND r.grade_id IS NULL AND size($grade_ids) > 0 AND r.group IN $general_groups)
RETURN r.standard_id AS record_id, r.id AS row_id, 'requirement' AS kind, properties(r) AS data
ORDER BY r.grade_id, r.metric LIMIT $limit
"""

STANDARD_INFO = """
MATCH (s:Standard) WHERE s.id IN $standard_ids
OPTIONAL MATCH (s)-[:HAS_GRADE]->(g:Grade)
RETURN s.id AS record_id, s.id AS row_id, 'standard' AS kind,
       properties(s) {.*, grades: collect(g.code)} AS data
"""

TEST_METHODS = """
MATCH (s:Standard) WHERE s.id IN $standard_ids
MATCH (s)-[:HAS_TEST_METHOD]->(t:TestMethod)
RETURN s.id AS record_id, t.id AS row_id, 'test_method' AS kind, properties(t) AS data
"""

COMPLIANCE = """
MATCH (s:Standard) WHERE s.id IN $standard_ids
MATCH (s)-[:COVERED_BY]->(i:RegulationItem)-[:ITEM_OF]->(o:Regulation)
OPTIONAL MATCH (d:Regulation)-[x:DEFERS]->(i) WHERE x.valid_from <= $today AND $today < x.valid_until
RETURN i.id AS record_id, i.id AS row_id, 'qco_entry' AS kind,
       properties(i) {.*, order: o.number, order_title: o.title, deferred_by: d.number,
                      deferred_until: x.valid_until} AS data
"""

PROVISIONS_BY_TOPIC = """
MATCH (r:Regulation)-[:HAS_PROVISION]->(p:Provision) WHERE p.topic IN $topics
RETURN p.id AS record_id, p.id AS row_id, 'provision' AS kind,
       properties(p) {.*, regulation: r.title} AS data
"""

GOLD_LAW_TOPICS = ["Mandatory hallmarking", "Hallmarking exemptions", "What a hallmark shows", "Checking a hallmark"]
REMEDY_TOPICS = ["Compensation", "Complaints", "Defective ISI-marked goods", "Testing your gold"]
VERIFY_TOPICS = ["What a hallmark shows", "Checking a hallmark", "Buying jewellery"]
GENERAL_GROUPS = ["marking", "dimensional", "sampling", "packing", "test_condition", "scope"]

# intent -> templates to run (in order)
PLAN = {
    "limit": ["REQUIREMENTS"],
    "compare": ["REQUIREMENTS", "STANDARD_INFO"],
    "explain": ["STANDARD_INFO", "REQUIREMENTS"],
    "process": ["TEST_METHODS", "STANDARD_INFO"],
    "verify": ["STANDARD_INFO", "REQUIREMENTS"],
    "compliance": ["COMPLIANCE", "STANDARD_INFO"],
    "remedy": [],
    "out_of_scope": [],
    "injection": [],
}
QUERIES = {
    "REQUIREMENTS": REQUIREMENTS,
    "STANDARD_INFO": STANDARD_INFO,
    "TEST_METHODS": TEST_METHODS,
    "COMPLIANCE": COMPLIANCE,
    "PROVISIONS_BY_TOPIC": PROVISIONS_BY_TOPIC,
}


def queries_for(intent: str, category: str, has_ids: bool) -> list[tuple[str, dict]]:
    """(template name, extra params) to run for this intent. Templates needing ids are skipped without them."""
    runs: list[tuple[str, dict]] = [(name, {}) for name in PLAN[intent]] if has_ids else []
    if intent == "remedy":
        runs.append(("PROVISIONS_BY_TOPIC", {"topics": REMEDY_TOPICS}))
    if intent == "verify" and category == "gold":
        runs.append(("PROVISIONS_BY_TOPIC", {"topics": VERIFY_TOPICS}))
    if intent == "compliance" and category == "gold":
        runs.append(("PROVISIONS_BY_TOPIC", {"topics": GOLD_LAW_TOPICS}))
    return runs


def run_templates(session, intent, resolved, today: str, limit: int = 120) -> list[dict]:
    base = {
        "standard_ids": resolved.standard_ids,
        "grade_ids": resolved.grade_ids,
        "today": today,
        "general_groups": GENERAL_GROUPS,
        "limit": limit,
    }
    rows: list[dict] = []
    seen = set()
    for name, extra in queries_for(intent.intent, intent.category, bool(resolved.standard_ids)):
        for r in session.run(QUERIES[name], **base, **extra):
            if r["row_id"] not in seen:
                seen.add(r["row_id"])
                rows.append({"template": name, **dict(r)})
    return rows
