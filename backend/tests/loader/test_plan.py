import csv

import pytest

from friday.loader.neo4j_load import LoadRefused, compare, load
from friday.loader.plan import build_plan, clean
from friday.preprocess.parts import build_parts

STD = {
    "id": "std:IS-1-2000",
    "is_number": "IS 1",
    "part": "",
    "year": "2000",
    "title": "T",
    "plain_name": "t",
    "summary": "s",
    "source_id": "src:IS-1-2000",
    "status": "current",
    "kind": "product",
    "category": "steel",
}
GRADE = {
    "id": "grade:IS-1-2000:G1",
    "standard_id": "std:IS-1-2000",
    "code": "G 1",
    "added_by": "",
    "source_id": "src:IS-1-2000",
    "page": "1",
}
REQ = {
    "id": "req:IS-1-2000:G1:ys",
    "standard_id": "std:IS-1-2000",
    "grade_id": "grade:IS-1-2000:G1",
    "metric_label": "Yield",
    "limit_type": "min",
    "value": "500",
    "value_max": "",
    "unit": "MPa",
    "condition": "",
    "original_text": "500",
    "source_id": "src:IS-1-2000",
    "page": "1",
    "test_method_id": "",
    "amended_by": "",
    "size_min_mm": "",
    "size_max_mm": "",
}


def _manifest(tmp_path):
    path = tmp_path / "manifest.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "file",
                "category",
                "doc_id",
                "kind",
                "amends",
                "status",
                "pages",
                "bytes",
                "sha256",
                "upload_name",
                "note",
            ],
        )
        w.writeheader()
        w.writerow(
            {
                "file": "steel/IS-1-2000.pdf",
                "category": "steel",
                "kind": "standard",
                "status": "use",
                "pages": "3",
                "sha256": "x",
            }
        )
    return path


def _plan(tmp_path, **extra):
    tables = {"standards": [STD], "grades": [GRADE], "requirements": [REQ], **extra}
    return build_plan(tables, build_parts(tables, extracted=tmp_path), manifest=_manifest(tmp_path))


def test_plan_derives_links_and_types(tmp_path):
    plan = _plan(tmp_path)
    assert plan.errors == []
    rels = {(r, a, b) for r, a, b, _ in plan.rels}
    assert ("HAS_GRADE", "std:IS-1-2000", "grade:IS-1-2000:G1") in rels
    assert ("HAS_REQUIREMENT", "grade:IS-1-2000:G1", "req:IS-1-2000:G1:ys") in rels
    assert ("BELONGS_TO", "req:IS-1-2000:G1:ys", "std:IS-1-2000") in rels
    assert ("CITES", "std:IS-1-2000", "src:IS-1-2000") in rels
    req_node = next(n for n in plan.nodes["Requirement"])
    assert req_node["value"] == 500.0 and "value_max" not in req_node  # numbers typed, blanks dropped


def test_plan_rejects_dangling_link(tmp_path):
    links = [
        {
            "from_id": "std:IS-1-2000",
            "rel": "SUPERSEDED_BY",
            "to_id": "std:NOPE",
            "valid_from": "",
            "valid_until": "",
            "source_id": "",
            "clause": "",
            "note": "",
        }
    ]
    plan = _plan(tmp_path, links=links)
    assert any("std:NOPE does not exist" in e for e in plan.errors)


def test_load_refuses_plan_with_errors(tmp_path):
    plan = _plan(tmp_path)
    plan.errors.append("boom")
    with pytest.raises(LoadRefused):
        load(plan, driver=None)  # never touches the driver


def test_compare(tmp_path):
    plan = _plan(tmp_path)
    nodes, rels = plan.summary()
    assert compare(plan, {"nodes": dict(nodes), "rels": dict(rels)}) == []
    assert compare(plan, {"nodes": {}, "rels": {}})


def test_clean():
    assert clean({"value": "0.25", "unit": "%", "value_max": ""}) == {"value": 0.25, "unit": "%"}
