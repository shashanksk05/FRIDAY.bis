"""Every intent template must run against the live graph (skipped when Neo4j is not available)."""

import pytest

from friday.intent.resolve import Resolved
from friday.intent.schema import Intent
from friday.intent.templates import PLAN, run_templates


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


@pytest.mark.parametrize("intent", sorted(PLAN))
@pytest.mark.parametrize("category", ["steel", "gold"])
def test_every_template_runs(session, intent, category):
    resolved = Resolved(["std:IS-1786-2008", "std:IS-1417-2016"], ["grade:IS-1786-2008:Fe500D"])
    rows = run_templates(session, Intent(intent=intent, category=category), resolved, "2026-12-11")
    assert all({"record_id", "row_id", "kind", "data", "template"} <= set(r) for r in rows)
