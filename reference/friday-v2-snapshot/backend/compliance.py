"""One-glance compliance badge for a standard: is the ISI mark compulsory for this product?

The badge is worked out from data every record already has: its QCO status text and the
Quality Control Orders it is GOVERNED_BY. Regulations (laws, orders, procedures) get no badge.
"""

UPLOADED_TYPE = "Uploaded document (not verified)"

# level -> label shown on the badge
LEVELS = {
    "mandatory": "ISI mark mandatory",
    "pending": "Mandatory - date to be decided",
    "unconfirmed": "Status unconfirmed",
    "voluntary": "Voluntary",
    "method": "Test method - no ISI mark",
    "uploaded": "Uploaded - not verified",
}


def _governing_orders(regs: list[dict]) -> list[dict]:
    return [g for g in regs if g.get("rel") == "GOVERNED_BY" and str(g.get("type", "")).startswith("QCO")]


def compliance_badge(std: dict, regs: list[dict]) -> dict | None:
    """std: the record's scalar fields; regs: its links to regulations ({id, type, rel}).
    Returns {"level", "label", "detail"} or None for regulations."""
    if std.get("kind") == "regulation":
        return None
    if std.get("source_type") == UPLOADED_TYPE:
        return {"level": "uploaded", "label": LEVELS["uploaded"],
                "detail": "Added by a user from a PDF. It has not been checked against BIS records."}

    status = (std.get("qco_status") or "").strip()
    low = status.lower()
    orders = _governing_orders(regs)
    names = ", ".join(g["id"] for g in orders if g.get("type") == "QCO")

    def badge(level: str, detail: str) -> dict:
        return {"level": level, "label": LEVELS[level], "detail": detail}

    if low in ("", "not applicable"):
        return badge("method", "A test method, sampling or apparatus standard. It is used to check products; "
                               "it is not itself a product that carries the ISI mark.")
    if "unconfirmed" in low:
        return badge("unconfirmed", status)
    if "to be decided" in low:
        return badge("pending", f"Added to {names or 'a Quality Control Order'}; the date it becomes "
                                "compulsory has not been decided yet.")
    if orders:
        detail = f"Covered by {names or orders[0]['id']}: it may not be made, sold or stored for sale " \
                 "without the ISI mark under a BIS licence."
        if any(g.get("type") == "QCO amendment" for g in orders):
            detail += " A later amendment defers some entries - check the dates."
        return badge("mandatory", detail)
    if low.startswith("mandatory"):
        return badge("mandatory", status)
    return badge("voluntary", "No Quality Control Order makes the ISI mark compulsory for it. BIS "
                              "certification is optional, though buyers may still ask for it.")
