import json

import pytest

from friday.trace import Trace, list_traces, load_trace


def test_step_records_output_status_and_timing(tmp_path):
    t = Trace("Is Fe 500D better than Fe 500?", trace_dir=tmp_path)
    with t.step("guards.regex", question_len=30) as out:
        out["verdict"] = "pass"
    [s] = t.steps
    assert s["name"] == "guards.regex"
    assert s["inputs"] == {"question_len": 30}
    assert s["output"] == {"verdict": "pass"}
    assert s["status"] == "ok"
    assert s["duration_ms"] >= 0


def test_error_is_recorded_and_reraised(tmp_path):
    t = Trace(trace_dir=tmp_path)
    with pytest.raises(ValueError), t.step("llm.generate"):
        raise ValueError("schema mismatch")
    assert t.steps[0]["status"] == "error"
    assert t.steps[0]["error"] == "ValueError: schema mismatch"


def test_save_and_load_round_trip(tmp_path):
    t = Trace("What does 22K mean?", trace_dir=tmp_path)
    with t.step("intent", model="x") as out:
        out["ids"] = {"IS 1417"}
    path = t.save()
    assert path.parent.name == t.id[:8]
    loaded = load_trace(t.id[:12], tmp_path)
    assert loaded["question"] == "What does 22K mean?"
    assert loaded["steps"][0]["output"]["ids"] == ["IS 1417"]
    assert json.loads(path.read_text()) == loaded


def test_list_is_newest_first_and_unknown_id_fails(tmp_path):
    a, b = Trace(trace_dir=tmp_path), Trace(trace_dir=tmp_path)
    a.id, b.id = "20261210T100000-aaaaaa", "20261210T110000-bbbbbb"
    a.save()
    b.save()
    assert [p.stem for p in list_traces(tmp_path)] == [b.id, a.id]
    with pytest.raises(FileNotFoundError):
        load_trace("nope", tmp_path)
