"""Turn retrieved standards into JSON the frontend renders (vis-network graph + Chart.js charts)."""
from backend.compliance import compliance_badge

CATEGORY_ORDER = ["composition", "physical", "mechanical", "strength", "chemical", "toxic",
                  "testing", "marking"]
CATEGORY_LABELS = {
    "composition": "Composition",
    "physical": "Physical limits",
    "mechanical": "Mechanical properties",
    "strength": "Compressive strength",
    "chemical": "Chemical limits",
    "toxic": "Toxic substances",
    "testing": "Testing frequency",
    "marking": "Packing & marking",
}


def _fmt(v) -> str:
    return f"{v:g}" if isinstance(v, (int, float)) else str(v)


def _unit(u) -> str:
    return (u or "").replace("m2/kg", "m\u00b2/kg")


def category_of(metric: str, explicit: str | None = None) -> str:
    """Datasets can tag a parameter with an explicit category; otherwise name rules apply."""
    if explicit:
        return explicit
    m = metric.lower()
    if m.startswith("compressive"):
        return "strength"
    if m.startswith(("fineness", "soundness", "setting")):
        return "physical"
    if m.startswith(("fly ash", "slag")):
        return "composition"
    return "chemical"


def param_item(p: dict) -> dict:
    sym = {"min": "\u2265 ", "max": "\u2264 "}.get(p.get("kind"), "")
    if p.get("value_text"):
        val = p["value_text"]
    elif p.get("value") is not None:
        val = _fmt(p["value"])
    else:
        val = ""
    grade = p.get("grade")
    if p["metric"] == "Compressive strength":
        g = f"{grade} Grade" if str(grade).isdigit() else str(grade)
        label = f"{g} \u00b7 {p['age_days']} days"
    else:
        label = p["metric"] + (f" \u00b7 {grade}" if grade else "")
    return {"label": label, "value": f"{sym}{val} {_unit(p.get('unit'))}".strip(), "metric": p["metric"]}


def series_label(std: dict, grade: str | None) -> str:
    base = f"IS {std['number']}"
    if not grade:
        return base
    return f"{base} - {grade} Grade" if str(grade).isdigit() else f"{base} - {grade}"


LEGAL_CATS = {
    "GOVERNED_BY": ("qco", "Governing order (QCO)", "governed by"),
    "CERTIFIED_UNDER": ("scheme", "Certification scheme", "certified under"),
    "LEGAL_BASIS": ("law", "Legal basis", "legal basis"),
    "ISSUED_UNDER": ("issued", "Issued under", "issued under"),
}


def _clip(s: str, n: int) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "\u2026"


def graph_model(items: list[dict], highlight: list[str]) -> dict:
    """Structured graph for the frontend: one hub per standard / regulation, grouped into
    categories (legal links, requirements, key facts, test methods, related standards), plus
    links between hubs that share test methods, references or a governing order."""
    standards = []
    for it in items:
        s = it["std"]
        is_reg = s.get("kind") == "regulation"
        cats = []

        by_rel: dict[str, list[dict]] = {}
        for g in it.get("regs", []):
            by_rel.setdefault(g["rel"], []).append(
                {"id": g["id"], "label": _clip(g["id"], 44), "value": _clip(g.get("summary") or g.get("type", ""), 90)})
        for rel, (key, label, relation) in LEGAL_CATS.items():
            if rel in by_rel:
                cats.append({"key": key, "label": label, "relation": relation, "kind": "legal", "items": by_rel[rel]})

        if is_reg and it.get("facts"):
            cats.append({"key": "facts", "label": "Key facts", "relation": "key facts", "kind": "requirement",
                         "items": [{"label": f["label"], "value": f["value"], "metric": f["label"]}
                                   for f in it["facts"]]})
        buckets: dict[str, list[dict]] = {}
        for p in it["params"]:
            buckets.setdefault(category_of(p["metric"], p.get("category")), []).append(param_item(p))
        keys = [k for k in CATEGORY_ORDER if k in buckets] + [k for k in buckets if k not in CATEGORY_ORDER]
        for k in keys:
            cats.append({"key": k, "label": CATEGORY_LABELS.get(k, k.replace("_", " ").title()),
                         "relation": "specifies", "kind": "requirement", "items": buckets[k]})
        if it["tests"]:
            cats.append({"key": "tests", "label": "Test methods", "relation": "tested by", "kind": "test",
                         "items": [{"id": t["id"], "label": t["id"], "value": t.get("name", "")}
                                   for t in it["tests"]]})
        if it.get("covers"):
            cats.append({"key": "covers", "label": "Standards covered", "relation": "covers", "kind": "ref",
                         "items": [{"id": c["id"], "label": c["id"], "value": _clip(c.get("title", ""), 70)}
                                   for c in it["covers"]]})
        if it["refs"]:
            cats.append({"key": "refs", "label": "Related standards", "relation": "refers to", "kind": "ref",
                         "items": [{"id": r["id"], "label": r["id"], "value": r.get("title", "")}
                                   for r in it["refs"]]})
        standards.append({
            "id": s["id"], "number": s.get("number", ""), "title": s.get("title", ""),
            "year": s.get("year") or None, "summary": s.get("summary", ""), "domain": s.get("domain", ""),
            "kind": s.get("kind", "standard"),
            "products": list(it["products"]), "product_label": "Type" if is_reg else "Applies to",
            "product_rel": "is a" if is_reg else "applies to",
            "highlight": s["id"] in highlight, "categories": cats,
            "badge": compliance_badge(s, it.get("regs", [])),
        })

    links = []
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            tests = sorted({t["id"] for t in a["tests"]} & {t["id"] for t in b["tests"]})
            refs = sorted({r["id"] for r in a["refs"]} & {r["id"] for r in b["refs"]}
                          | {g["id"] for g in a.get("regs", [])} & {g["id"] for g in b.get("regs", [])})
            if tests or refs:
                links.append({"a": a["std"]["id"], "b": b["std"]["id"], "tests": tests, "refs": refs})
    return {"standards": standards, "links": links}


def chart_payload(items: list[dict]) -> dict:
    """strength: strength-vs-age lines per grade. compare: metrics shared by >=2 series (bar chart)."""
    strength: dict[str, dict[int, float]] = {}
    metrics: dict[str, dict] = {}

    for it in items:
        std = it["std"]
        for p in it["params"]:
            v = p.get("value")
            if v is None:
                continue
            label = series_label(std, p.get("grade"))
            if p["metric"] == "Compressive strength":
                strength.setdefault(label, {})[int(p["age_days"])] = v
                if p["age_days"] == 28:
                    m = metrics.setdefault("Compressive strength @ 28 days",
                                           {"unit": "MPa", "kind": "min", "series": {}})
                    m["series"][label] = v
            else:
                m = metrics.setdefault(p["metric"], {"unit": p.get("unit", ""),
                                                      "kind": p.get("kind", ""), "series": {},
                                                      "cat": category_of(p["metric"], p.get("category"))})
                m["series"][label] = v

    ages = sorted({a for s in strength.values() for a in s})
    strength_out = None
    if strength:
        strength_out = {
            "ages": ages,
            "series": [{"name": n, "data": [d.get(a) for a in ages]} for n, d in strength.items()],
        }
    compare = [
        {"metric": name, "unit": m["unit"], "kind": m["kind"],
         "series": [{"name": n, "value": v} for n, v in m["series"].items()]}
        for name, m in metrics.items() if len(m["series"]) >= 2
    ]
    # with many shared metrics (e.g. rebar grades) keep mechanical/physical limits ahead of chemistry
    rank = {k: i for i, k in enumerate(CATEGORY_ORDER)}
    cat = {name: m.get("cat", "chemical") for name, m in metrics.items()}
    compare.sort(key=lambda c: (not c["metric"].startswith("Compressive"),
                                rank.get(cat.get(c["metric"], "chemical"), 99), c["metric"]))
    return {"strength": strength_out, "compare": compare[:8]}
