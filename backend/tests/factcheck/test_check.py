from friday.factcheck.check import check_claim, evidence_index, fact_check
from friday.llm.answer import Answer
from friday.retrieval.assemble import Record

REC = Record(
    "item:X:51",
    "regulation_item",
    "S.O. 3716(E) entry 51",
    [
        "- [item:X:51] ISI mark compulsory for utensil sheets from 2024-08-30 (SO-3716E-2024, p.47)",
        "- Deferral by S.O. 3300(E) [reg:SO-3300E-2026]: from 2026-06-22 until 2027-03-31 — IN FORCE TODAY",
    ],
)
STD = Record(
    "std:IS-1786-2008",
    "standard",
    "IS 1786:2008 — TMT bars",
    [
        "Plain name: TMT bars.",
        "- [req:Fe500D:ys] Fe 500D · Yield strength: at least 500 MPa (IS-1786-2008-A3, p.2)",
        "- [req:Fe500D:el] Fe 500D · Elongation at break: at least 16 % (IS-1786-2008-A3, p.2)",
    ],
)
EV = evidence_index([REC, STD])


def _check(text, ids, question="q"):
    return check_claim("verdict", text, ids, EV, question)


def test_dates_are_checked_whole():
    assert _check("Deferred until 2027-03-31.", ["reg:SO-3300E-2026"]).ok
    assert not _check("Deferred until 2027-04-30.", ["reg:SO-3300E-2026"]).ok


def test_numbers_and_units_must_match_cited_lines():
    assert _check("Fe 500D needs at least 500 MPa.", ["req:Fe500D:ys"]).ok
    assert "number 550" in _check("Fe 500D needs 550 MPa.", ["req:Fe500D:ys"]).errors[0]
    assert any("unit" in e for e in _check("Fe 500D needs 500 mm.", ["req:Fe500D:ys"]).errors)


def test_citing_a_standard_does_not_make_its_body_evidence():
    assert not _check("Fe 500D yield is at least 500 MPa.", ["std:IS-1786-2008"]).ok


def test_unknown_ids_codes_and_uncited_numbers():
    assert "not in the context" in _check("Yes.", ["req:nope"]).errors[0]
    assert not _check("Under IS 2062 it is 500 MPa.", ["req:Fe500D:ys"]).ok  # IS 2062 not in cited lines
    assert not _check("It is 500 MPa.", []).ok
    assert _check("Your 1.5 gram ring is exempt.", [], question="Does a 1.5 gram ring need a hallmark?").ok


def test_fact_check_splits_kept_and_removed():
    ans = Answer.model_validate(
        {
            "verdict": {"text": "Yes, at least 500 MPa.", "node_ids": ["req:Fe500D:ys"]},
            "explanation": [
                {"text": "Elongation at least 16 %.", "node_ids": ["req:Fe500D:el"]},
                {"text": "Elongation at least 18 %.", "node_ids": ["req:Fe500D:el"]},
            ],
        }
    )
    fc = fact_check(ans, [REC, STD], "q")
    assert fc.verdict.ok and len(fc.kept) == 2 and len(fc.removed) == 1
    assert fc.cited_ids == ["req:Fe500D:ys", "req:Fe500D:el"]


def test_small_record_id_backs_all_its_lines():
    assert _check("Deferred by S.O. 3300(E) until 2027-03-31.", ["item:X:51"]).ok
