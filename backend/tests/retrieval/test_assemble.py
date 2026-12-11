import pytest

from friday.retrieval.assemble import Assembly, Record, Subgraph, fmt_value


def test_fmt_value():
    assert fmt_value({"limit_type": "min", "value": 500.0, "unit": "MPa"}) == "at least 500 MPa"
    assert fmt_value({"limit_type": "range", "value": -7.0, "value_max": 7.0, "unit": "%"}) == "-7 to 7 %"
    assert fmt_value({"limit_type": "text", "original_text": "see clause"}) == "see clause"


def _graph():
    sg = Subgraph()
    for nid in ("std", "grade", "req1", "req2", "item", "order"):
        sg.add(nid, "X", nid, "test", {"source_id": "src:a", "page": "1", "emb_bge_base": [0.1]})
    sg.edges = [
        {"from": "std", "to": "grade", "rel": "HAS_GRADE"},
        {"from": "grade", "to": "req1", "rel": "R"},
        {"from": "grade", "to": "req2", "rel": "R"},
        {"from": "std", "to": "item", "rel": "COVERED_BY"},
        {"from": "item", "to": "order", "rel": "ITEM_OF"},
    ]
    return sg


def test_node_keeps_source_and_drops_vectors():
    n = _graph().nodes["std"]
    assert n["source"] == {"source_id": "src:a", "page": "1"} and "emb_bge_base" not in n["data"]


def test_prune_keeps_cited_named_and_bridges():
    pruned = _graph().prune(cited={"req1"}, named={"std"})
    assert set(pruned.nodes) == {"std", "grade", "req1"}  # grade bridges the named standard and the cited row
    assert {(e["from"], e["to"]) for e in pruned.edges} == {("std", "grade"), ("grade", "req1")}


def test_unmatched_names_reach_the_context():
    a = Assembly([Record("std:x", "standard", "X", ["- line"])], Subgraph(), [], ["Fe 600S"])
    assert "'Fe 600S' is not a grade or product in FRIDAY's data" in a.context and "guess" not in a.context


@pytest.fixture
def session():
    try:
        from neo4j import GraphDatabase

        from friday.config.settings import load_settings

        s = load_settings()
        driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
        driver.verify_connectivity()
    except Exception:
        pytest.skip("Neo4j not available")
    with driver, driver.session() as ses:
        yield ses


def test_live_deferral_is_assembled(session):
    from friday.retrieval.assemble import assemble

    a = assemble(session, ["item:SO-3716E-2024:51"], today="2026-12-11")
    assert "until 2027-03-31" in a.context and "IN FORCE TODAY" in a.context
    assert any(e["rel"] == "DEFERS" for e in a.subgraph.edges)


def test_live_superseded_record_brings_its_replacement(session):
    from friday.retrieval.assemble import assemble

    a = assemble(session, ["reg:SO-574E-2024"], today="2026-12-11")
    assert [r.id for r in a.records] == ["reg:SO-574E-2024", "reg:SO-3716E-2024"]
    assert "151 steel products" in a.context
    assert any("which is superseded" in w for w in a.subgraph.nodes["reg:SO-3716E-2024"]["why"])


def test_prune_expands_cited_small_records():
    pruned = _graph().prune(cited={"item"}, named=set(), expand={"item"})
    assert {"item", "order", "std"} <= set(pruned.nodes)


def test_expansion_does_not_bridge_in_siblings():
    sg = Subgraph()
    for nid in ("item51", "item52", "order", "deferral"):
        sg.add(nid, "X", nid, "test")
    sg.edges = [
        {"from": "item51", "to": "order", "rel": "ITEM_OF"},
        {"from": "deferral", "to": "item51", "rel": "D"},
        {"from": "item52", "to": "order", "rel": "ITEM_OF"},
        {"from": "deferral", "to": "item52", "rel": "D"},
    ]
    assert set(sg.prune({"item51"}, set(), {"item51"}).nodes) == {"item51", "order", "deferral"}
