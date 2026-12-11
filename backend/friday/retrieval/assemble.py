"""Whole-record assembly and the answer subgraph (D-11, D-26, D-76, D-78).

Search finds records by small parts; this module returns them *whole*:
  * `records`: each record rendered as text for the LLM, every fact line tagged with its node id, so the answer
    can cite exactly what it used (D-26);
  * `subgraph`: only the query-related nodes and the links between them (D-76), each with its data, source and
    the reason it is there (D-78), for the Knowledge Graph tab (D-77). `prune()` cuts it down to the nodes the
    answer cited plus the entities the question named, once the answer exists.
Everything comes from Neo4j; nothing here generates text beyond formatting stored values.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

TOP_RECORDS = 3
HIDDEN_LABELS = ("Part", "Source")  # search plumbing never appears in the answer graph (D-76)
EDGE_SKIP = ("CITES", "PART_OF")


@dataclass
class Record:
    id: str
    type: str
    title: str
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join([f"## {self.title} [{self.id}]", *self.lines])

    @property
    def chars(self) -> int:
        return len(self.text)


@dataclass
class Subgraph:
    nodes: dict[str, dict] = field(default_factory=dict)
    edges: list[dict] = field(default_factory=list)

    def add(
        self, node_id: str, label: str, title: str, why: str, data: dict | None = None, highlight: bool = False
    ) -> None:
        data = dict(data or {})
        source = {k: data.pop(k) for k in ("source_id", "page", "clause", "table") if k in data}
        for k in [k for k in data if k.startswith("emb_")]:
            data.pop(k)
        if node_id in self.nodes:  # a node met again keeps every reason and fills in data it lacked
            n = self.nodes[node_id]
            if why not in n["why"]:
                n["why"].append(why)
            n["highlight"] = n["highlight"] or highlight
            n["data"] = data | n["data"]
            n["source"] = source | n["source"]
            return
        self.nodes[node_id] = {
            "id": node_id,
            "label": label,
            "title": title,
            "why": [why],
            "data": data,
            "source": source,
            "highlight": highlight,
        }

    def prune(self, cited: set[str], named: set[str], expand: set[str] | None = None) -> Subgraph:
        """Keep cited nodes and the entities the question named, plus nodes that link two of those (one step);
        then add the direct neighbours of the nodes in `expand` (cited small records: their order, deferral,
        regulation). Bridges are only found between cited/named nodes, so expansions never pull in more."""
        core = set(cited) | set(named)
        nbrs: dict[str, set[str]] = {}
        for e in self.edges:
            nbrs.setdefault(e["from"], set()).add(e["to"])
            nbrs.setdefault(e["to"], set()).add(e["from"])
        bridges = {b for b, ns in nbrs.items() if b not in core and len(ns & core) >= 2}
        keep = core | bridges
        for x in expand or set():
            keep |= nbrs.get(x, set())

        def role(k: str) -> str:  # why the node is drawn: what the answer used, what you asked about, a link
            return "cited" if k in cited else "named" if k in named else "link" if k in bridges else "context"

        out = Subgraph(
            {
                k: v | {"role": role(k), "highlight": v["highlight"] or k in cited}
                for k, v in self.nodes.items()
                if k in keep
            }
        )
        seen: set[tuple] = set()
        for e in self.edges:
            key = (e["from"], e["rel"], e["to"])
            if e["from"] in out.nodes and e["to"] in out.nodes and key not in seen:
                seen.add(key)
                out.edges.append(e)
        return out

    def to_dict(self) -> dict:
        return {"nodes": list(self.nodes.values()), "edges": [edge_view(e) for e in self.edges]}


EDGE_LABELS = {  # plain words for each link, for the graph view (D-78)
    "HAS_GRADE": "has grade",
    "HAS_REQUIREMENT": "requires",
    "BELONGS_TO": "part of",
    "TESTED_BY": "tested by",
    "HAS_TEST_METHOD": "uses test",
    "AMENDED_BY": "changed by",
    "AMENDS": "amends",
    "ADDS_GRADE": "adds grade",
    "SUPERSEDED_BY": "replaced by",
    "EDITION_OF": "other edition",
    "COVERED_BY": "made compulsory by",
    "ITEM_OF": "entry of",
    "DEFERS": "postpones",
    "HAS_PROVISION": "contains rule",
    "REQUIRES_STANDARD": "requires standard",
}


def edge_view(e: dict) -> dict:
    """One edge as the page draws it: stable id, raw relation and a plain label."""
    return e | {
        "id": f"{e['from']}|{e['rel']}|{e['to']}",
        "label": EDGE_LABELS.get(e["rel"], e["rel"].lower().replace("_", " ")),
    }


@dataclass
class Assembly:
    records: list[Record]
    subgraph: Subgraph
    named: list[str]  # node ids the question named (resolved by the intent step)
    unmatched: list[str]  # names the question used that are not in the data, e.g. "Fe 600S"

    @property
    def context(self) -> str:
        parts = [r.text for r in self.records]
        if self.unmatched:
            parts.append(
                "## Not in the data\n"
                + "\n".join(f"- '{u}' is not a grade or product in FRIDAY's data." for u in self.unmatched)
            )
        return "\n\n".join(parts)


# ----------------------------------------------------------------------------------------------- formatting
def fmt_value(r: dict) -> str:
    unit = f" {r['unit']}" if r.get("unit") and r["unit"] not in ("ratio",) else ""
    v, vmax = num(r.get("value")), num(r.get("value_max"))
    return {
        "min": f"at least {v}{unit}",
        "max": f"at most {v}{unit}",
        "exact": f"{v}{unit}",
        "range": f"{v} to {vmax}{unit}",
    }.get(r.get("limit_type"), r.get("original_text", ""))


def num(x) -> str:
    if x is None:
        return ""
    return f"{x:g}" if isinstance(x, float) else str(x)


def src(r: dict) -> str:
    bits = [
        r.get("source_id", "").removeprefix("src:"),
        f"p.{r['page']}" if r.get("page") else "",
        f"cl. {r['clause']}" if r.get("clause") else "",
    ]
    return "(" + ", ".join(b for b in bits if b) + ")"


def requirement_line(r: dict, grade_code: str) -> str:
    who = grade_code or "All grades"
    extra = []
    if r.get("condition"):
        extra.append(r["condition"])
    if r.get("formula"):
        extra.append(f"formula: {r['formula']}")
    if r.get("history"):
        extra.append(f"earlier: {r['history']}")
    tail = f" — {'; '.join(extra)}" if extra else ""
    return f"- [{r['id']}] {who} · {r['metric_label']}: {fmt_value(r)}{tail} {src(r)}"


# ----------------------------------------------------------------------------------------------- per record type
def standard_record(ses, sid: str, today: str, sg: Subgraph, focus_grades: set[str]) -> Record:
    s = ses.run("MATCH (s:Standard {id:$id}) RETURN properties(s) AS s", id=sid).single()["s"]
    part = f" (Part {s['part']})" if s.get("part") else ""
    rec = Record(sid, "standard", f"{s['is_number']}{part}:{s['year']} — {s['title']}")
    rec.lines.append(f"Plain name: {s['plain_name']}. Status: {s['status']}. {s['summary']}")
    grades = {
        r["id"]: r["code"]
        for r in ses.run(
            "MATCH (:Standard {id:$id})-[:HAS_GRADE]->(g) RETURN g.id AS id, g.code AS code ORDER BY g.id", id=sid
        )
    }
    if grades:
        rec.lines.append("Grades: " + ", ".join(grades.values()))
    for a in ses.run(
        "MATCH (a:Amendment)-[:AMENDS]->(:Standard {id:$id}) RETURN properties(a) AS a ORDER BY a.number", id=sid
    ):
        a = a["a"]
        rec.lines.append(f"- [{a['id']}] Amendment {a['number']} ({a['issued']}): {a['summary']}")
    for sup in ses.run(
        "MATCH (s:Standard {id:$id})-[:SUPERSEDED_BY]-(o:Standard) RETURN o.id AS id, o.status AS st, "
        "o.is_number + ':' + o.year AS name",
        id=sid,
    ):
        rec.lines.append(f"- Edition link: {sup['name']} [{sup['id']}] is {sup['st']}")
        sg.add(sup["id"], "Standard", sup["name"], f"other edition of {s['is_number']}")
        sg.edges.append({"from": sid, "to": sup["id"], "rel": "EDITION_OF"})
    for row in ses.run(
        """
        MATCH (:Standard {id:$id})-[:COVERED_BY]->(i:RegulationItem)-[:ITEM_OF]->(o:Regulation)
        OPTIONAL MATCH (d:Regulation)-[x:DEFERS]->(i)
        RETURN properties(i) AS i, o.id AS oid, o.number AS onum, o.title AS otitle,
               collect({by: d.number, byid: d.id, f: x.valid_from, u: x.valid_until}) AS defs""",
        id=sid,
    ):
        i = row["i"]
        active = [d for d in row["defs"] if d["by"] and d["f"] <= today < d["u"]]
        state = (
            f"NOT enforced until {active[0]['u']} (deferred by {active[0]['by']})"
            if active
            else "in force (no deferral in force today)"
        )
        excl = f"; {i['exclusions']}" if i.get("exclusions") else ""
        rec.lines.append(
            f"- [{i['id']}] ISI mark compulsory under {row['onum']} ({row['otitle']}), entry "
            f"{i['serial']}, from {i.get('in_force_from') or i.get('in_force_text')}{excl}: {state}"
        )
        sg.add(i["id"], "RegulationItem", f"{row['onum']} entry {i['serial']}", f"QCO entry for {s['is_number']}", i)
        sg.add(row["oid"], "Regulation", row["onum"], "the order that makes the ISI mark compulsory")
        sg.edges += [
            {"from": sid, "to": i["id"], "rel": "COVERED_BY"},
            {"from": i["id"], "to": row["oid"], "rel": "ITEM_OF"},
        ]
        for d in active:
            sg.add(d["byid"], "Regulation", d["by"], f"defers this entry until {d['u']}")
            sg.edges.append(
                {
                    "from": d["byid"],
                    "to": i["id"],
                    "rel": "DEFERS",
                    "props": {"valid_from": d["f"], "valid_until": d["u"]},
                }
            )
    for t in ses.run("MATCH (:Standard {id:$id})-[:HAS_TEST_METHOD]->(t) RETURN properties(t) AS t", id=sid):
        t = t["t"]
        rec.lines.append(f"- [{t['id']}] Test: {t['title']} — {t['plain_summary']}")
    rec.lines.append("Requirements:")
    rows = ses.run(
        "MATCH (r:Requirement {standard_id:$id}) RETURN properties(r) AS r "
        "ORDER BY r.grade_id, r.group, r.metric, r.size_min_mm, r.age_h",
        id=sid,
    )
    for r in rows:
        r = r["r"]
        code = grades.get(r.get("grade_id", ""), "")
        rec.lines.append(requirement_line(r, code))
        if r.get("grade_id") in focus_grades:
            sg.add(
                r["id"],
                "Requirement",
                f"{code}: {r['metric_label']} {fmt_value(r)}",
                f"limit for {code}, the grade in your question",
                r,
            )
            sg.edges.append({"from": r["grade_id"], "to": r["id"], "rel": "HAS_REQUIREMENT"})
    for gid in focus_grades & set(grades):
        sg.add(gid, "Grade", grades[gid], "the grade in your question", highlight=True)
        sg.edges.append({"from": sid, "to": gid, "rel": "HAS_GRADE"})
    return rec


def provision_record(ses, pid: str, sg: Subgraph) -> Record:
    row = ses.run(
        """MATCH (r:Regulation)-[:HAS_PROVISION]->(p:Provision {id:$id})
                     RETURN properties(p) AS p, r.id AS rid, r.title AS rt, r.number AS rn, r.kind AS rk""",
        id=pid,
    ).single()
    p = row["p"]
    rec = Record(pid, "provision", f"{p['topic']} — {row['rt']}")
    kind = "BIS guidance, not law" if p.get("confidence") == "guidance" else "law"
    rec.lines.append(f"- [{pid}] {p['plain_rule']} ({kind}) {src(p)}")
    rec.lines.append(f'  Source wording: "{p["original_text"]}"')
    for k in ("condition", "history"):
        if p.get(k):
            rec.lines.append(f"  {k.title()}: {p[k]}")
    for sib in ses.run(
        """MATCH (r:Regulation {id:$rid})-[:HAS_PROVISION]->(q:Provision {topic:$topic})
                          WHERE q.id <> $id RETURN properties(q) AS q""",
        rid=row["rid"],
        topic=p["topic"],
        id=pid,
    ):
        q = sib["q"]
        rec.lines.append(f"- [{q['id']}] Related, same topic: {q['plain_rule']} {src(q)}")
    sg.add(row["rid"], "Regulation", row["rn"] or row["rt"], f"the {row['rk']} this rule comes from")
    sg.edges.append({"from": row["rid"], "to": pid, "rel": "HAS_PROVISION"})
    return rec


def item_record(ses, iid: str, today: str, sg: Subgraph) -> Record:
    row = ses.run(
        """MATCH (i:RegulationItem {id:$id})-[:ITEM_OF]->(o:Regulation)
                     OPTIONAL MATCH (s:Standard)-[:COVERED_BY]->(i)
                     RETURN properties(i) AS i, o.id AS oid, o.number AS onum, o.title AS ot,
                            s.id AS sid, s.plain_name AS sname""",
        id=iid,
    ).single()
    i = row["i"]
    rec = Record(iid, "regulation_item", f"{row['onum']} entry {i['serial']}: {i.get('is_number', '')} {i['product']}")
    excl = f" ({i['exclusions']})" if i.get("exclusions") else ""
    rec.lines.append(
        f"- [{iid}] {row['ot']}: ISI mark compulsory for {i['product']}{excl} from "
        f"{i.get('in_force_from') or i.get('in_force_text')} {src(i)}"
    )
    sg.add(row["oid"], "Regulation", row["onum"], "the order this entry belongs to")
    sg.edges.append({"from": iid, "to": row["oid"], "rel": "ITEM_OF"})
    for d in ses.run(
        """MATCH (d:Regulation)-[x:DEFERS]->(:RegulationItem {id:$id})
                        RETURN d.id AS id, d.number AS n, x.valid_from AS f, x.valid_until AS u, x.note AS note
                        ORDER BY f""",
        id=iid,
    ):
        now = "IN FORCE TODAY: the entry is not enforced" if d["f"] <= today < d["u"] else "lapsed or not yet"
        rec.lines.append(f"- Deferral by {d['n']} [{d['id']}]: from {d['f']} until {d['u']} — {now}")
        sg.add(d["id"], "Regulation", d["n"], f"defers this entry {d['f']} → {d['u']}")
        sg.edges.append(
            {"from": d["id"], "to": iid, "rel": "DEFERS", "props": {"valid_from": d["f"], "valid_until": d["u"]}}
        )
    if row["sid"]:
        rec.lines.append(f"- Covered standard: {row['sname']} [{row['sid']}]")
        sg.add(row["sid"], "Standard", row["sname"], "the standard this entry makes compulsory")
        sg.edges.append({"from": row["sid"], "to": iid, "rel": "COVERED_BY"})
    return rec


def regulation_record(ses, rid: str, today: str, sg: Subgraph) -> Record:
    r = ses.run("MATCH (r:Regulation {id:$id}) RETURN properties(r) AS r", id=rid).single()["r"]
    rec = Record(rid, "regulation", f"{r['title']} ({r.get('number', '')})")
    dates = ", ".join(f"{k.replace('_', ' ')} {r[k]}" for k in ("issued", "published", "in_force_from") if r.get(k))
    rec.lines.append(f"- [{rid}] {r['summary']} {dates}")
    for link in ses.run(
        """MATCH (r:Regulation {id:$id})-[x:SUPERSEDED_BY|AMENDS]-(o:Regulation)
                           RETURN type(x) AS t, startNode(x).id = $id AS out, o.id AS oid, o.number AS on""",
        id=rid,
    ):
        verb = {
            ("SUPERSEDED_BY", True): "is superseded by",
            ("SUPERSEDED_BY", False): "supersedes",
            ("AMENDS", True): "amends",
            ("AMENDS", False): "is amended by",
        }[(link["t"], link["out"])]
        rec.lines.append(f"- This {verb} {link['on']} [{link['oid']}]")
        sg.add(link["oid"], "Regulation", link["on"], f"{verb.split()[-1]} link")
        sg.edges.append(
            {"from": rid if link["out"] else link["oid"], "to": link["oid"] if link["out"] else rid, "rel": link["t"]}
        )
    for p in ses.run(
        "MATCH (:Regulation {id:$id})-[:HAS_PROVISION]->(p) RETURN properties(p) AS p ORDER BY p.id", id=rid
    ):
        p = p["p"]
        rec.lines.append(f"- [{p['id']}] {p['topic']}: {p['plain_rule']} {src(p)}")
    deferred = ses.run(
        """MATCH (:Regulation {id:$id})-[x:DEFERS]->(i) RETURN count(i) AS n,
                          min(x.valid_until) AS first, max(x.valid_until) AS last""",
        id=rid,
    ).single()
    if deferred["n"]:
        rec.lines.append(
            f"- Defers {deferred['n']} QCO entries, until between {deferred['first']} and {deferred['last']}"
        )
    return rec


def replacements(ses, ids: list[str]) -> dict[str, str]:
    """Superseded record -> the record that replaces it (follows a chain of supersessions to the end)."""
    out = {}
    for rid in ids:
        row = ses.run(
            "MATCH (a {id:$id})-[:SUPERSEDED_BY*1..3]->(b) WHERE NOT (b)-[:SUPERSEDED_BY]->() "
            "RETURN b.id AS id LIMIT 1",
            id=rid,
        ).single()
        if row:
            out[rid] = row["id"]
    return out


# ----------------------------------------------------------------------------------------------- entry point
def assemble(
    ses,
    record_ids: list[str],
    named: list[str] | None = None,
    focus_grades: list[str] | None = None,
    unmatched: list[str] | None = None,
    today: str | None = None,
    scores: dict[str, float] | None = None,
    extra_ids: list[str] | None = None,
) -> Assembly:
    """record_ids: records to give the LLM (search results first); the standards the question named and the
    records the intent templates found (extra_ids, D-73) are added after them."""
    today = today or dt.date.today().isoformat()
    named, focus = list(named or []), set(focus_grades or [])
    ids = list(
        dict.fromkeys([*record_ids[:TOP_RECORDS], *[n for n in named if n.startswith("std:")], *(extra_ids or [])])
    )
    replaces = replacements(ses, ids)  # D-79: a superseded record brings its replacement
    for old, new in replaces.items():
        if new not in ids:
            ids.insert(ids.index(old) + 1, new)
    replaced_by = {new: old for old, new in replaces.items()}
    sg = Subgraph()
    records = []
    for rid in ids:
        label = ses.run("MATCH (n {id:$id}) RETURN labels(n)[0] AS l, properties(n) AS p", id=rid).single()
        if not label:
            continue
        lab, props = label["l"], label["p"]
        why = (
            "named in your question"
            if rid in named
            else f"replaces {replaced_by[rid]}, which is superseded"
            if rid in replaced_by
            else ("one of the best matches for your question" if scores and rid in scores else "found by search")
        )
        title = props.get("plain_name") or props.get("plain_rule") or props.get("product") or props.get("title") or rid
        sg.add(rid, lab, title[:80], why, props, highlight=True)
        if lab == "Standard":
            records.append(standard_record(ses, rid, today, sg, focus))
        elif lab == "Provision":
            records.append(provision_record(ses, rid, sg))
        elif lab == "RegulationItem":
            records.append(item_record(ses, rid, today, sg))
        elif lab == "Regulation":
            records.append(regulation_record(ses, rid, today, sg))
    edges, seen = [], set()
    for e in sg.edges:  # drop duplicates and any link to a node that is not in the graph
        key = (e["from"], e["to"], e["rel"])
        if key not in seen and e["from"] in sg.nodes and e["to"] in sg.nodes:
            seen.add(key)
            edges.append(e)
    sg.edges = edges
    return Assembly(records, sg, named + sorted(focus), list(unmatched or []))
