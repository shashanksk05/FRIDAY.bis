import hashlib
import re

import numpy as np

from backend.chunking import build_chunks, split_text
from backend.data import extract_numbers, load_standards
from backend.rag import Friday
from backend.stores import LocalStore
from backend.viz import chart_payload, graph_model


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder so tests need no model download."""
    dim = 4096

    def _vec(self, text):
        v = np.zeros(self.dim)
        for w in re.findall(r"[a-z0-9]+", text.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1
        n = np.linalg.norm(v)
        return (v / n if n else v).tolist()

    def embed_passages(self, texts):
        return [self._vec(t) for t in texts]

    def embed_query(self, text):
        return self._vec(text)


def make_friday():
    stds = load_standards()
    chunks = build_chunks(stds)
    emb = FakeEmbedder()
    store = LocalStore(stds, chunks, emb.embed_passages([c["text"] for c in chunks]))
    return Friday(store, emb, llm=None)


def test_extract_numbers():
    assert extract_numbers("compare IS 269 and IS1489 (Part 1)") == ["269", "1489"]


def test_split_text_overlap_and_limit():
    text = " ".join(f"Sentence number {i} has a few words in it." for i in range(60))
    parts = split_text(text, max_words=60, overlap=15)
    assert len(parts) > 3
    assert all(len(p.split()) <= 75 for p in parts)


def test_chunks_are_prefixed_with_origin():
    chunks = build_chunks(load_standards())
    assert len(chunks) >= 100
    assert all(f"{c['standard_id']} > " in c["text"] for c in chunks)
    assert len({c["id"] for c in chunks}) == len(chunks)


def test_structured_fields_flow_into_chunks():
    """The sample structure (status, scheme, QCO, licence, marking, source, last verified) is
    flattened into labelled text before chunking."""
    std = next(s for s in load_standards() if s["id"] == "IS 269:2015")
    for f in ("status", "scheme", "qco", "licence", "marking", "sale_rule", "source_url", "last_verified"):
        assert std[f], f
    text = " ".join(c["text"] for c in build_chunks([std]))
    assert "S.O. 191(E)" in text and "Scheme-I" in text   # QCO named in IS 269's own BIS-sourced record
    assert "Last verified" in text and "ISI marking rules" in text


def test_named_standard_is_always_retrieved():
    ans = make_friday().ask("Compare IS 269 and IS 1489")
    assert "IS 269:2015" in ans.std_ids and "IS 1489 (Part 1):2015" in ans.std_ids


def test_graph_and_charts_for_comparison():
    ans = make_friday().ask("Compare IS 269 and IS 1489")
    m = graph_model(ans.graph, ans.std_ids[:2])
    by_id = {s["id"]: s for s in m["standards"]}
    assert "IS 269:2015" in by_id and "IS 1489 (Part 1):2015" in by_id
    assert sum(s["highlight"] for s in m["standards"]) == 2
    cats = {c["key"]: c for c in by_id["IS 269:2015"]["categories"]}
    assert {"qco", "scheme", "law", "strength", "physical", "chemical", "tests", "refs"} <= set(cats)
    assert cats["qco"]["relation"] == "governed by" and cats["scheme"]["relation"] == "certified under"
    assert any(i["value"].startswith("\u2265 53") for i in cats["strength"]["items"])
    link = next(l for l in m["links"] if {l["a"], l["b"]} == {"IS 269:2015", "IS 1489 (Part 1):2015"})
    assert "IS 4031 (Part 6):1988" in link["tests"] and "Scheme-I (ISI Mark)" in link["refs"]
    c = chart_payload(ans.graph)
    assert c["strength"]["ages"] == [3, 7, 28]


def test_api_chat_endpoint():
    from fastapi.testclient import TestClient

    from backend import api

    api.state.update(friday=make_friday(), note="test", llm=False)
    client = TestClient(api.app)  # no `with` -> lifespan (model download) is skipped
    r = client.post("/api/chat", json={"message": "strength of 53 grade OPC (IS 269)"})
    assert r.status_code == 200
    body = r.json()
    assert body["sources"] and body["graph"]["standards"] and "charts" in body and body["disclaimer"]
    assert client.get("/").status_code == 200
    assert len(client.get("/api/standards").json()) == len(load_standards())
    assert len(client.get("/api/examples").json()) >= 4
    assert client.get("/api/health").json()["ok"] is True


def test_make_llm_selection():
    from backend.config import Config
    from backend.llm import make_llm

    base = dict(neo4j_uri="", neo4j_user="", neo4j_password="", neo4j_database="neo4j",
                embed_model="e")
    assert make_llm(Config(**base)) is None
    assert make_llm(Config(**base, gemini_api_key="k")).label.startswith("Gemini")


def test_rag_uses_llm_when_present():
    class StubLLM:
        label = "stub"
        def complete(self, system, messages, max_tokens=800):
            assert "Context:" in messages[-1]["content"]
            return "stub answer [1]"

    f = make_friday()
    f.llm = StubLLM()
    ans = f.ask("What is the fineness of OPC?")
    assert ans.text == "stub answer [1]" and not ans.note


def test_three_domains_are_loaded():
    from backend.data import load_domains
    doms = load_domains()
    assert [d["domain"] for d in doms] == ["cement", "steel", "isi"]
    assert len(doms[0]["standards"]) >= 16 and len(doms[1]["standards"]) >= 10
    assert len(doms[2]["regulations"]) >= 9 and all(d["examples"] for d in doms)


def test_every_link_points_to_a_real_record():
    recs = {s["id"] for s in load_standards()}
    for s in load_standards():
        for r in s["regs"]:
            assert r["id"] in recs, (s["id"], r["id"])
        for d in s.get("covers", []):
            assert d in recs, (s["id"], d)


def test_legal_questions_reach_the_right_records():
    f = make_friday()
    assert "Cement Quality Control Order, 2003" in f.ask("is it legal to sell cement without ISI mark").std_ids
    assert any(i in f.ask("what is the penalty under the BIS Act for selling covered products without the mark").std_ids
               for i in ("BIS Act, 2016", "Surveillance and enforcement", "Quality Control Orders (QCOs)"))
    assert "Scheme-I (ISI Mark)" in f.ask("how long is an ISI licence valid and what are the fees").std_ids
    assert f.ask("compare Fe 500 and Fe 500D TMT bars").std_ids[0] == "IS 1786:2008"


def test_regulation_hub_has_key_facts_and_covers():
    ans = make_friday().ask("what does the steel quality control order require")
    m = graph_model(ans.graph, ans.std_ids[:1])
    qco = next(s for s in m["standards"] if s["id"] == "Steel and Steel Products (Quality Control) Order, 2024")
    keys = {c["key"] for c in qco["categories"]}
    assert {"facts", "covers"} <= keys and qco["product_rel"] == "is a"


def test_steel_comparison_chart_and_graph():
    ans = make_friday().ask("compare Fe 500 and Fe 500D yield stress")
    ys = next(m for m in chart_payload(ans.graph)["compare"] if m["metric"] == "Yield stress")
    assert {s["name"] for s in ys["series"]} >= {"IS 1786 - Fe 500", "IS 1786 - Fe 500D"}
    m = graph_model(ans.graph, ans.std_ids[:2])
    mech = next(cat for s in m["standards"] if s["id"] == "IS 1786:2008" for cat in s["categories"] if cat["key"] == "mechanical")
    assert any(i["label"] == "Yield stress \u00b7 Fe 500D" and i["value"] == "\u2265 500 MPa" for i in mech["items"])


def test_text_only_dataset_edit_triggers_a_reload():
    """Editing a record's text keeps the record and chunk counts the same; the fingerprint must still change,
    so a Neo4j database loaded earlier (Docker volume or AuraDB) is reloaded instead of serving old text."""
    import copy

    from backend.stores import Neo4jStore, dataset_fingerprint

    stds = load_standards()
    edited = copy.deepcopy(stds)
    edited[0]["summary"] += " (edited)"
    fp = dataset_fingerprint(stds, "e5")
    assert fp == dataset_fingerprint(copy.deepcopy(stds), "e5")
    assert fp != dataset_fingerprint(edited, "e5") and fp != dataset_fingerprint(stds, "other-model")

    class FakeNeo4j(Neo4jStore):
        def __init__(self, stored):
            self.stored = stored

        def _run(self, query, **params):
            return [{"fp": self.stored}] if self.stored is not None else []

    assert FakeNeo4j(fp).is_ready(fp)
    assert not FakeNeo4j(dataset_fingerprint(edited, "e5")).is_ready(fp)
    assert not FakeNeo4j(None).is_ready(fp)     # databases loaded before fingerprints existed reload once
