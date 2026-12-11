from friday.intent.resolve import GraphIndex, norm, resolve
from friday.intent.schema import Intent
from friday.intent.templates import queries_for

INDEX = GraphIndex.from_rows(
    [
        {"id": "std:IS-1786-2008", "is_number": "IS 1786", "part": "", "status": "current"},
        {"id": "std:IS-2062-2011", "is_number": "IS 2062", "part": "", "status": "superseded"},
        {"id": "std:IS-2062-1-2025", "is_number": "IS 2062", "part": "1", "status": "current"},
        {"id": "std:IS-1417-2016", "is_number": "IS 1417", "part": "", "status": "current"},
    ],
    [
        {"id": "grade:IS-1786-2008:Fe500D", "code": "Fe 500D", "standard_id": "std:IS-1786-2008"},
        {"id": "grade:IS-1417-2016:22K", "code": "22 K", "standard_id": "std:IS-1417-2016"},
    ],
)


def _intent(**kw):
    return Intent(**({"intent": "limit", "category": "steel"} | kw))


def test_norm():
    assert norm("Fe500D") == norm("Fe 500 D") == "fe500d"
    assert norm("22 carat") == norm("22K") == norm("22 kt") == "22k"


def test_product_alias_and_grade():
    r = resolve(_intent(product="TMT bars", grades=["Fe500D"]), INDEX)
    assert r.standard_ids == ["std:IS-1786-2008"] and r.grade_ids == ["grade:IS-1786-2008:Fe500D"]


def test_current_edition_wins_and_grade_implies_standard():
    assert resolve(_intent(is_numbers=["IS 2062"]), INDEX).standard_ids == ["std:IS-2062-1-2025"]
    r = resolve(_intent(category="gold", grades=["22 carat"]), INDEX)
    assert r.grade_ids == ["grade:IS-1417-2016:22K"] and "std:IS-1417-2016" in r.standard_ids


def test_unmatched_grade_is_reported():
    assert resolve(_intent(grades=["Fe 999"]), INDEX).unmatched_grades == ["Fe 999"]


def test_template_plan():
    assert [n for n, _ in queries_for("limit", "steel", True)] == ["REQUIREMENTS"]
    assert queries_for("limit", "steel", False) == []  # nothing to look up without ids
    assert [n for n, _ in queries_for("remedy", "gold", False)] == ["PROVISIONS_BY_TOPIC"]
    assert queries_for("injection", "none", True) == []


def test_is_numbers_count_only_if_typed():
    guessed = _intent(is_numbers=["IS 2062"], product="stainless steel sheets")
    assert resolve(guessed, INDEX, "Is ISI compulsory for stainless steel sheets?").standard_ids == []
    assert resolve(guessed, INDEX, "Does IS 2062 cover stainless sheets?").standard_ids == ["std:IS-2062-1-2025"]


def test_quality_suffix_resolves_but_unknown_grade_does_not():
    idx = GraphIndex.from_rows(
        [
            {"id": "std:IS-2062-1-2025", "is_number": "IS 2062", "part": "1", "status": "current"},
            {"id": "std:IS-1786-2008", "is_number": "IS 1786", "part": "", "status": "current"},
        ],
        [
            {"id": "grade:IS-2062-1-2025:E250", "code": "E 250", "standard_id": "std:IS-2062-1-2025"},
            {"id": "grade:IS-1786-2008:Fe600", "code": "Fe 600", "standard_id": "std:IS-1786-2008"},
        ],
    )
    assert resolve(_intent(grades=["E 250 BR"]), idx).grade_ids == ["grade:IS-2062-1-2025:E250"]
    assert resolve(_intent(grades=["Fe 600S"]), idx).unmatched_grades == ["Fe 600S"]


def test_product_name_in_grade_list_is_not_unmatched():
    idx = GraphIndex.from_rows(
        [{"id": "std:IS-1489-1-2015", "is_number": "IS 1489", "part": "1", "status": "current"}], []
    )
    r = resolve(_intent(category="cement", grades=["PPC"]), idx)
    assert r.unmatched_grades == [] and r.standard_ids == ["std:IS-1489-1-2015"]
