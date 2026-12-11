"""The browsable knowledge graph for the Knowledge Graph tab (D-77, D-78, D-86).

Before any question the tab shows an overview: every standard, grade, order, order entry, rule, amendment and
test method, and the links between them (~340 nodes). The 919 requirement lines (one per value, e.g. "Fe 500D
yield strength at least 500 MPa") are left out of the overview and load when the user opens a standard or grade
(`expand`). Search plumbing (Part) never appears; Source nodes are folded into each node's `source`.

Nodes and edges have the same shape as the answer graph in the verdict card (friday.retrieval.assemble), so the
page draws both with one component and node ids match across the overview, answers and sessions.
"""

from __future__ import annotations

from pathlib import PurePosixPath

from friday.retrieval.assemble import edge_view, fmt_value

OVERVIEW_LABELS = ("Standard", "Grade", "Regulation", "RegulationItem", "Provision", "Amendment", "TestMethod")
HIDDEN = ("Part", "Source")
SKIP_RELS = ("CITES", "PART_OF")
SOURCE_KEYS = ("source_id", "page", "clause", "table")
EXPAND_LIMIT = 400


def node_title(label: str, p: dict, std_names: dict[str, str]) -> str:
    std = std_names.get(p.get("standard_id", ""), "")
    if label == "Standard":
        return p.get("plain_name") or p.get("is_number") or p["id"]
    if label == "Grade":
        return f"{p.get('code', p['id'])}" + (f" ({std})" if std else "")
    if label == "Requirement":
        return f"{p.get('metric_label') or p.get('metric', '')}: {fmt_value(p)}".strip(": ")
    if label == "Regulation":
        return p.get("number") or p.get("title") or p["id"]
    if label == "RegulationItem":
        return p.get("product") or p["id"]
    if label == "Provision":
        return p.get("topic") or p.get("clause") or p["id"]
    if label == "Amendment":
        return f"{std} Amendment {p.get('number', '')}".strip()
    return p.get("title") or p["id"]


class GraphView:
    def __init__(self, driver):
        self.driver = driver
        self._overview: dict | None = None
        self._sources: dict[str, dict] | None = None
        self._std_names: dict[str, str] | None = None

    # ------------------------------------------------------------------ lookups (the graph is static between loads)
    def _run(self, query: str, **params) -> list:
        with self.driver.session() as ses:
            return list(ses.run(query, **params))

    @property
    def sources(self) -> dict[str, dict]:
        if self._sources is None:
            self._sources = {
                r["s"]["id"]: {
                    "file": PurePosixPath(r["s"].get("file", "")).name,
                    "kind": r["s"].get("kind"),
                    "pages": r["s"].get("pages"),
                }
                for r in self._run("MATCH (s:Source) RETURN properties(s) AS s")
            }
        return self._sources

    @property
    def std_names(self) -> dict[str, str]:
        if self._std_names is None:
            self._std_names = {
                r["id"]: r["n"] for r in self._run("MATCH (s:Standard) RETURN s.id AS id, s.is_number AS n")
            }
        return self._std_names

    def node_view(self, label: str, props: dict, why: str = "", role: str = "overview") -> dict:
        data = {k: v for k, v in props.items() if not k.startswith("emb_")}
        source = {k: data.pop(k) for k in SOURCE_KEYS if k in data}
        return self.with_source(
            {
                "id": props["id"],
                "label": label,
                "title": node_title(label, props, self.std_names)[:80],
                "why": [why] if why else [],
                "data": data,
                "source": source,
                "highlight": False,
                "role": role,
            }
        )

    def with_source(self, node: dict) -> dict:
        """Add the source document's file name and kind (D-78) and a flag for data the owner has not yet
        confirmed (data/review): the page can show it as 'unconfirmed'."""
        src = node.get("source") or {}
        info = self.sources.get(src.get("source_id", ""), {})
        node["source"] = src | {k: v for k, v in info.items() if v is not None}
        node["flagged"] = (node.get("data") or {}).get("review") == "flagged"
        return node

    def enrich(self, card: dict) -> dict:
        """Source details for a verdict card: its answer graph's nodes and its "Why we're sure" records (both are
        built from the assembler's nodes, which know only the source id, page and clause)."""
        for n in (card.get("graph") or {}).get("nodes", []):
            self.with_source(n)
        for w in card.get("why_sure", []):
            src = w.get("source") or {}
            info = self.sources.get(src.get("source_id", ""), {})
            w["source"] = src | {k: v for k, v in info.items() if v is not None}
        return card

    # ------------------------------------------------------------------ endpoints
    def overview(self) -> dict:
        if self._overview is None:
            rows = self._run(
                """MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels)
                   OPTIONAL MATCH (n)-[:HAS_REQUIREMENT]->(r:Requirement)
                   RETURN labels(n)[0] AS label, properties(n) AS p, count(r) AS hidden
                   ORDER BY label, p.id""",
                labels=list(OVERVIEW_LABELS),
            )
            nodes = []
            for r in rows:
                n = self.node_view(r["label"], r["p"])
                n["hidden_children"] = r["hidden"]  # requirement lines that load on expand
                # light overview: stored values load on click (/api/graph/node), keep only what styling needs
                n["data"] = {k: n["data"][k] for k in ("category", "kind", "status") if k in n["data"]}
                nodes.append(n)
            edges = self._run(
                """MATCH (a)-[x]->(b)
                   WHERE any(l IN labels(a) WHERE l IN $labels) AND any(l IN labels(b) WHERE l IN $labels)
                     AND NOT type(x) IN $skip
                   RETURN a.id AS f, type(x) AS t, b.id AS to, properties(x) AS props""",
                labels=list(OVERVIEW_LABELS),
                skip=list(SKIP_RELS),
            )
            self._overview = {
                "nodes": nodes,
                "edges": [edge_view(self._edge(e)) for e in edges],
                "counts": self.counts(),
            }
        return self._overview

    def node(self, node_id: str) -> dict | None:
        rows = self._run(
            """MATCH (n {id:$id}) WHERE NOT any(l IN labels(n) WHERE l IN $hidden)
               OPTIONAL MATCH (n)-[x]-(m) WHERE NOT any(l IN labels(m) WHERE l IN $hidden)
               RETURN labels(n)[0] AS label, properties(n) AS p, labels(m)[0] AS ml, count(DISTINCT m) AS c""",
            id=node_id,
            hidden=list(HIDDEN),
        )
        if not rows:
            return None
        n = self.node_view(rows[0]["label"], rows[0]["p"])
        n["neighbours"] = {r["ml"]: r["c"] for r in rows if r["ml"]}
        return n

    def expand(self, node_id: str) -> dict | None:
        """The node's direct neighbours (requirement lines included) and the links to them."""
        if self.node(node_id) is None:
            return None
        rows = self._run(
            """MATCH (n {id:$id})-[x]-(m) WHERE NOT any(l IN labels(m) WHERE l IN $hidden)
                 AND NOT type(x) IN $skip
               RETURN labels(m)[0] AS label, properties(m) AS p, type(x) AS t,
                      startNode(x) = n AS out, properties(x) AS props
               ORDER BY label, p.id LIMIT $limit""",
            id=node_id,
            hidden=list(HIDDEN),
            skip=list(SKIP_RELS),
            limit=EXPAND_LIMIT,
        )
        nodes, edges = {}, []
        for r in rows:
            mid = r["p"]["id"]
            nodes.setdefault(mid, self.node_view(r["label"], r["p"], role="context"))
            f, t = (node_id, mid) if r["out"] else (mid, node_id)
            edges.append(edge_view(self._edge({"f": f, "t": r["t"], "to": t, "props": r["props"]})))
        return {
            "node_id": node_id,
            "nodes": list(nodes.values()),
            "edges": edges,
            "truncated": len(rows) >= EXPAND_LIMIT,
        }

    def counts(self) -> dict:
        rows = self._run(
            "MATCH (n) WHERE NOT any(l IN labels(n) WHERE l IN $hidden) RETURN labels(n)[0] AS l, count(*) AS c",
            hidden=list(HIDDEN),
        )
        return {r["l"]: r["c"] for r in rows}

    @staticmethod
    def _edge(row) -> dict:
        e = {"from": row["f"], "to": row["to"], "rel": row["t"]}
        if row["props"]:
            e["props"] = dict(row["props"])
        return e
