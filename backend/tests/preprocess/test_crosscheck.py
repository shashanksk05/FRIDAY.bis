import json

from friday.preprocess.crosscheck import find_number, number_variants, review_sheet, validate, verify

REQ = dict(
    grade_id="",
    group="mechanical",
    metric="m",
    metric_label="Thing",
    value_max="",
    unit="MPa",
    original_text="x",
    condition="",
    size_min_mm="",
    size_max_mm="",
    age_h="",
    formula="",
    amended_by="",
    history="",
    test_method_id="",
    clause="1",
    table="",
    review="",
    review_note="",
    standard_id="std:A",
)


def _req(rid, value, page="1", source="src:A", limit="min", **kw):
    return {**REQ, "id": rid, "value": value, "limit_type": limit, "page": page, "source_id": source, **kw}


def test_number_variants():
    assert {"0.3", "0.30", "0.300"} <= set(number_variants("0.3"))
    assert "1 018.3" in number_variants("1018.3")
    assert "7" in number_variants("-7")


def test_find_number_respects_boundaries():
    assert find_number("0.25", "Carbon 0.25 max")
    assert not find_number("0.25", "Carbon 0.255 max")
    assert not find_number("5", "15 percent")
    assert find_number("0.3", "Carbon 0.30")
    assert find_number("2.5", "Not more than 2·5")
    assert find_number("0.78", "with 0'78 times the water")
    assert find_number("6", "for more than six months")
    assert not find_number("6", "sixty")
    assert find_number("2000", "a fee of two thousand rupees")
    assert find_number("90", "within ninety days")
    assert not find_number("78", "with 0'78 times")
    assert find_number("24", "Substitute '24 ± 1 hours'")


def test_validate_catches_duplicates_and_dangling_refs():
    tables = {
        "standards": [{"id": "std:A", "source_id": "src:A"}],
        "grades": [],
        "requirements": [_req("r1", "1"), _req("r1", "x", grade_id="grade:missing"), _req("r2", "5", limit="range")],
    }
    errors = validate(tables, {"src:A"})
    assert any("duplicate id r1" in e for e in errors)
    assert any("grade:missing" in e for e in errors)
    assert any("not a number" in e for e in errors)
    assert any("range" in e for e in errors)


def test_verify_statuses(tmp_path):
    with (tmp_path / "A.jsonl").open("w") as f:
        for page, text in [(1, "yield 500 MPa"), (2, "ratio 1.08")]:
            f.write(json.dumps({"page": page, "text": text}) + "\n")
    rows = [_req("ok", "500"), _req("near", "1.08"), _req("miss", "999"), _req("t", "", limit="text")]
    status = {c.row["id"]: c.status for c in verify(rows, tmp_path)}
    assert status == {"ok": "found", "near": "nearby", "miss": "not_found", "t": "text"}


def test_review_sheet_lists_flagged_rows(tmp_path):
    with (tmp_path / "A.jsonl").open("w") as f:
        f.write(json.dumps({"page": 1, "text": "yield 500"}) + "\n")
    rows = [_req("ok", "500"), _req("miss", "999"), _req("mine", "500", review="flagged", review_note="odd")]
    sheet = review_sheet("A", verify(rows, tmp_path), [])
    flagged = sheet.split("## 2.")[0]
    assert "`miss`" in flagged and "`mine`" in flagged and "`ok`" not in flagged
