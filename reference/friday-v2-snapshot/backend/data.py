"""Dataset loader.

Each backend/data/<domain>_standards.json holds *structured* records:
  standards[]   - an Indian Standard: identity, status, certification scheme, QCO, licence, marking,
                  sale rule, source, last-verified date + parameters/tests/references
  regulations[] - a law, scheme, QCO or procedure (BIS Act, Scheme-I, a Quality Control Order, ...)
                  with key facts, linked standards and a source

The structure is flattened into readable text sections *before* chunking, so every chunk carries
the same labelled facts (status, scheme, QCO, licence, marking, source) that appear on the
compliance card shown in the chat.
"""
import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DOMAIN_ORDER = ["cement", "steel", "isi"]
DOMAIN_LABELS = {"cement": "Cement", "steel": "Steel", "isi": "ISI Mark", "uploads": "Uploaded document (not verified)"}

_STD_RE = re.compile(r"\bIS\s*[:\-]?\s*(\d{3,5})", re.I)

# scalar fields stored on the graph node (so they are visible in Neo4j and usable by the UI)
COMPLIANCE_FIELDS = ["status", "amendments", "supersedes", "scheme", "qco", "qco_status", "licence",
                     "marking", "sale_rule", "source_title", "source_url", "source_type", "last_verified"]
REG_FIELDS = ["type", "issued_by", "reference", "date", "effective", "status", "source_title",
              "source_url", "source_type", "last_verified"]


def _standard_sections(s: dict) -> list[dict]:
    c = s.get("compliance", {})
    ident = f"{s['id']} ({s['title']})"
    out = [{"heading": "Regulatory status",
            "text": f"{ident} - product: {s['product']}. Standard status: {c.get('status', '-')}. "
                    f"Amendments: {c.get('amendments', '-')}. Supersedes: {c.get('supersedes', '-')}."},
           {"heading": "Certification and licence",
            "text": f"{s['id']} is certified under {c.get('scheme', '-')}. Governing order (QCO): {c.get('qco', '-')}. "
                    f"QCO status: {c.get('qco_status', '-')}. Licence: {c.get('licence', '-')}"},
           {"heading": "Marking and legal sale",
            "text": f"ISI marking rules for {s['id']}: {c.get('marking', '-')} "
                    f"Who may sell or purchase: {c.get('sale_rule', '-')}"},
           {"heading": "Source and verification",
            "text": f"Source for {s['id']}: {c.get('source_title', '-')} ({c.get('source_type', '-')}), "
                    f"{c.get('source_url', '-')}. Last verified: {c.get('last_verified', '-')}."}]
    return out


def _regulation_sections(r: dict) -> list[dict]:
    facts = "; ".join(f"{f['label']}: {f['value']}" for f in r.get("facts", []))
    head = (f"{r['title']} ({r['type']}). {r.get('summary', '')} Issued by: {r.get('issued_by', '-')}. "
            f"Reference: {r.get('reference', '-')}. Date: {r.get('date', '-')}. Status: {r.get('status', '-')}.")
    out = [{"heading": "Overview", "text": head}]
    if facts:
        out.append({"heading": "Key facts", "text": facts + "."})
    src = r.get("source", {})
    out.append({"heading": "Source and verification",
                "text": f"Source for {r['title']}: {src.get('title', '-')} ({src.get('type', '-')}), "
                        f"{src.get('url', '-')}. Last verified: {r.get('last_verified', '-')}."})
    return out


def _norm_standard(s: dict, domain: str) -> dict:
    s["domain"] = domain
    s.setdefault("kind", "standard")
    c = s.get("compliance", {})
    for f in COMPLIANCE_FIELDS:
        s[f] = c.get(f, "")
    s.setdefault("params", [])
    s.setdefault("tests", [])
    s.setdefault("refs", [])
    s.setdefault("regs", [])
    s["sections"] = list(s.get("sections", [])) + _standard_sections(s)
    for p in s["params"]:
        p["id"] = "|".join([s["id"], p["metric"], str(p.get("grade") or ""), str(p.get("age_days") or "")])
    return s


def _norm_regulation(r: dict, domain: str) -> dict:
    r["domain"] = domain
    r["kind"] = "regulation"
    r["number"] = ""
    r["year"] = None
    r["product"] = r["type"]
    r["products"] = [r["type"]]
    src = r.get("source", {})
    r["source_title"], r["source_url"], r["source_type"] = src.get("title", ""), src.get("url", ""), src.get("type", "")
    for f in REG_FIELDS:
        r.setdefault(f, "")
    r.setdefault("facts", [])
    r.setdefault("params", [])
    r.setdefault("tests", [])
    r.setdefault("refs", [])
    r["regs"] = [{"id": p, "rel": "ISSUED_UNDER"} for p in r.get("parents", [])]
    r["sections"] = _regulation_sections(r) + list(r.get("sections", []))
    return r


def load_domains(data_dir: Path = DATA_DIR) -> list[dict]:
    """Load every *_standards.json (one file per domain), tag records with their domain and
    flatten structured fields into sections."""
    files = sorted(Path(data_dir).glob("*_standards.json"),
                   key=lambda p: (DOMAIN_ORDER.index(p.stem.split("_")[0])
                                  if p.stem.split("_")[0] in DOMAIN_ORDER else 99, p.name))
    domains = []
    for f in files:
        raw = json.loads(f.read_text(encoding="utf-8"))
        raw["standards"] = [_norm_standard(s, raw["domain"]) for s in raw.get("standards", [])]
        raw["regulations"] = [_norm_regulation(r, raw["domain"]) for r in raw.get("regulations", [])]
        domains.append(raw)
    return domains


def load_standards(domain: str | None = None) -> list[dict]:
    """Every record (standards + regulations/procedures) - these are the graph hubs."""
    out = [r for d in load_domains() for r in d["standards"] + d["regulations"]]
    return [s for s in out if domain is None or s["domain"] == domain]


def extract_numbers(text: str) -> list[str]:
    """'compare IS 269 and IS1489' -> ['269', '1489']"""
    return list(dict.fromkeys(_STD_RE.findall(text)))
