from friday.eval.golden import check_golden

TABLES = {
    "standards": [{"id": "std:IS-1-2000", "summary": "Bars for concrete", "source_id": "src:x"}],
    "requirements": [
        {"id": "req:a", "standard_id": "std:IS-1-2000", "metric_label": "Yield strength", "value": "500", "unit": "MPa"}
    ],
    "provisions": [],
    "regulations": [],
    "regulation_items": [],
    "links": [],
}


def _golden(**q):
    base = {
        "id": "G1",
        "category": "steel",
        "intent": "limit",
        "question": "?",
        "expect_records": ["std:IS-1-2000"],
        "match": "all",
        "key_facts": ["500 MPa"],
        "must_not": [],
    }
    return {"intents": ["limit", "out_of_scope"], "questions": [base | q]}


def test_grounded_key_passes():
    assert check_golden(_golden(), TABLES) == ([], [])


def test_wrong_number_is_an_error():
    errors, _ = check_golden(_golden(key_facts=["550 MPa"]), TABLES)
    assert any("550" in e for e in errors)


def test_missing_record_and_bad_intent():
    errors, _ = check_golden(_golden(expect_records=["std:NOPE"], intent="guess"), TABLES)
    assert any("std:NOPE does not exist" in e for e in errors) and any("unknown intent" in e for e in errors)


def test_out_of_scope_expects_nothing():
    errors, _ = check_golden(_golden(intent="out_of_scope"), TABLES)
    assert any("should expect nothing" in e for e in errors)


def test_wordy_fact_warns_when_unrelated():
    _, warnings = check_golden(_golden(key_facts=["galvanised coating thickness"]), TABLES)
    assert warnings
