from friday.preprocess.parts import build_parts, check_parts, merge_and_cap, requirement_sentence, split_clauses

STD = {
    "id": "std:IS-1-2000",
    "is_number": "IS 1",
    "part": "",
    "year": "2000",
    "title": "Things",
    "plain_name": "things",
    "summary": "About things.",
    "source_id": "src:IS-1-2000",
    "status": "current",
}
REQ = {
    "id": "req:IS-1-2000:G1:yield_min",
    "standard_id": "std:IS-1-2000",
    "grade_id": "grade:IS-1-2000:G1",
    "metric_label": "Yield strength",
    "limit_type": "min",
    "value": "500",
    "value_max": "",
    "unit": "MPa",
    "condition": "",
    "original_text": "",
    "source_id": "src:IS-1-2000",
    "page": "3",
}


def test_requirement_sentence():
    s = requirement_sentence(REQ, "IS 1:2000", "things", "G 1")
    assert s == "IS 1:2000 (things) G 1 — Yield strength: at least 500 MPa."
    rng = dict(REQ, limit_type="range", value="-7", value_max="7", unit="%", condition="Bar size up to 10 mm")
    assert "-7 to 7 %" in requirement_sentence(
        rng, "IS 1:2000", "things", ""
    ) and "(Bar size up to 10 mm)" in requirement_sentence(rng, "IS 1:2000", "things", "")


def test_split_and_merge_clauses():
    text = "Foreword words\n7 TOLERANCES\n7.1 Lengths shall be cut within limits.\n7.2 Mass\n0.20 1.40 table row"
    chunks = split_clauses(text)
    assert [n for n, _ in chunks] == ["", "7", "7.1", "7.2"]  # '0.20 ...' is a table row, not a clause
    long = [("8", "Sentence. " * 400)]
    assert all(len(t) <= 1500 for _, t in merge_and_cap(long))
    assert len(merge_and_cap([("1", "short"), ("2", "x" * 300)])) == 1  # tiny chunk joined to the next


def test_build_and_check(tmp_path):
    tables = {
        "standards": [STD],
        "grades": [{"id": "grade:IS-1-2000:G1", "standard_id": "std:IS-1-2000", "code": "G 1"}],
        "requirements": [REQ],
        "regulations": [{"id": "reg:X", "title": "Order", "number": "S.O. 1(E)", "summary": "s", "source_id": "src:X"}],
        "provisions": [
            {
                "id": "prov:X:a",
                "regulation_id": "reg:X",
                "topic": "Fees",
                "plain_rule": "Pay 5.",
                "condition": "",
                "clause": "2",
                "confidence": "guidance",
                "source_id": "src:X",
                "page": "1",
            }
        ],
        "regulation_items": [],
        "links": [],
    }
    parts = build_parts(tables, extracted=tmp_path)
    kinds = sorted(p.kind for p in parts)
    assert kinds == ["provision", "requirement", "summary", "summary"]
    assert "not law" in next(p.text for p in parts if p.kind == "provision")
    assert check_parts(parts, tables) == []
