"""Steel and Steel Products (Quality Control) Order, 2024 (S.O. 3716(E)) with its amendments (D-51, D-59).

Schedule 1 (151 entries) is parsed from the extracted English text, because its layout is regular; Claude
checked the anomalies by hand (see FIXES). The deferral amendments are typed from S.O. 5134(E) and
S.O. 3300(E). Run from the repo root:  python3 -I data/transcribe/steel_qco.py
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import page_of, write_folder  # noqa: E402

SRC = "src:SO-3716E-2024-Steel-QCO"
REG = "reg:SO-3716E-2024"
ENGLISH_FROM = 32  # the Gazette prints Hindi first; the English order starts on PDF page 32
PUBLISHED = "2024-08-30"

# Standards already in the dataset: QCO entry -> record (D-42: the order follows later editions, clause 7)
NEWER = ("The order names the {old} edition; by its clause 7, revisions of the standard apply from their publication, "
         "so this entry now refers to {new}.")
IN_DATASET = {
    "IS 1786: 2008": ("std:IS-1786-2008", ""),
    "IS 2062: 2011": ("std:IS-2062-1-2025", NEWER.format(old="IS 2062:2011", new="IS 2062 (Part 1):2025")),
    "IS 432 (Part 1): 1982": ("std:IS-432-1-2026", NEWER.format(old="IS 432 (Part 1):1982", new="IS 432 (Part 1):2026")),
}

FIXES = {  # serial -> corrections for text broken across a page
    117: {"product": "Specification for Half Round Mild Steel Wire for The Manufacture of Split Pins.",
          "in_force_text": "With immediate effect"},
}

DATE = re.compile(r"With immediate\s*effect|6 months from the date of notification|\d{1,2}(?:st|nd|rd|th) \w+, \d{4}")
ISREF = re.compile(r"(IS(?:/ISO)?\s*\d+(?:\s*(?:\(\s*Part[-\s]*[\dIVX]+\s*\)|Part[-\s]*\d+))?\s*:\s*\d{4})")
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}

# Deferrals: (amending order, serials, from, until, words)
DEFERRALS = [
    ("reg:SO-5134E-2025", [24, 37, 48, 55, 68, 69, 73, 74, 75, 76, 77, 79, 81, 82, 83, 87, 88, 90, 95, 96, 97, 98, 99,
                           101, 104, 105, 106, 107, 112, 113, 114, 115, 116, 117, 118, 119, 120, 123, 124, 125, 150,
                           151], "2025-11-20", "2028-11-20",
     "shall not be operative for a period of 3 years from date of publication in the gazette", "2(a)"),
    ("reg:SO-5134E-2025", [49, 50, 60, 64, 86, 92, 93, 94, 102, 128, 132, 135, 137], "2025-11-20", "2026-11-20",
     "shall not be operative for a period of 1 year from date of publication in the gazette", "2(b)"),
    ("reg:SO-3300E-2026", [23, 129], "2026-06-22", "2029-06-22",
     "shall not be operative for a period of 3 years from date of publication in the gazette", "2(a)"),
    ("reg:SO-3300E-2026", [51, 52, 53], "2026-06-22", "2027-03-31",
     "shall not be operative for a period up to 31st March, 2027 from date of publication in the gazette", "2(b)"),
]


def iso(words: str) -> str:
    if words.startswith("With immediate"):
        return PUBLISHED
    m = re.match(r"(\d{1,2})(?:st|nd|rd|th) (\w+), (\d{4})", words)
    return f"{m.group(3)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}" if m else ""


def schedule_entries():
    raw_pages = {}
    for line in (Path(__file__).resolve().parents[1] / "extracted" / "SO-3716E-2024-Steel-QCO.jsonl").open():
        p = json.loads(line)
        raw_pages[p["page"]] = p["text"]
    raw = "\n".join(t for n, t in sorted(raw_pages.items()) if n >= ENGLISH_FROM)
    start = re.search(r"Schedule 1\s*\n\s*Sl\.", raw).start()  # the table heading, not the mentions in clause 2
    raw = raw[start:start + re.search(r"\nSchedule 2\s*\n", raw[start:]).start()]
    raw = re.sub(r"\n\s*\d*\s*THE GAZETTE OF INDIA.*\n|\n\[.*?\n", "\n", raw)
    flat = re.sub(r"\s+", " ", raw)
    segs = re.split(r"\s(\d{1,3})\.\s+(?=IS)", flat)
    for i in range(1, len(segs), 2):
        serial, txt = int(segs[i]), segs[i + 1]
        m = ISREF.match(txt)
        rest = txt[m.end():]
        product = re.split(r"\b\d{8}\b|With immediate|6 months from|\d{1,2}(?:st|nd|rd|th) \w+, \d{4}", rest)[0].strip()
        dates = DATE.findall(txt)
        yield {"serial": serial, "is_number": re.sub(r"\s+", " ", m.group(1)), "product": product,
               "hs": re.findall(r"\b\d{8}\b", txt), "in_force_text": dates[0] if dates else ""}


def main():
    items = []
    for e in schedule_entries():
        e.update(FIXES.get(e["serial"], {}))
        product, _, excl = e["product"].partition(" except ")
        words = re.sub(r"\s+", " ", e["in_force_text"]).strip()
        isnum_digits = re.search(r"\d+", e["is_number"]).group(0)
        page = page_of(SRC, f"{e['serial']}. {e['is_number'].split(':')[0].split('(')[0].split(' Part')[0]}",
                       ENGLISH_FROM - 1)
        note = ""
        if words.startswith("6 months"):
            note = "In force 6 months after notification (about end of February 2025); exact date not printed."
        if IN_DATASET.get(e["is_number"], ("", ""))[1]:
            note = (note + " " if note else "") + IN_DATASET[e["is_number"]][1]
        if e["serial"] in FIXES:
            note = (note + " " if note else "") + "Text broken across a page; corrected by hand."
        items.append({
            "id": f"item:SO-3716E-2024:{e['serial']}", "regulation_id": REG, "serial": str(e["serial"]),
            "is_number": e["is_number"], "product": product.strip(" .") + ("" if excl else ""),
            "standard_ref": IN_DATASET.get(e["is_number"], ("", ""))[0], "hs_codes": " ".join(e["hs"]),
            "exclusions": ("Except " + excl.strip(" .")) if excl else "", "in_force_from": iso(words),
            "in_force_text": words, "source_id": SRC, "page": str(page), "review": "", "review_note": note,
        })
        assert isnum_digits in e["is_number"]
    assert [int(i["serial"]) for i in items] == list(range(1, 152)), "Schedule 1 must have serials 1..151"

    regs = [
        {"id": REG, "kind": "order", "number": "S.O. 3716(E)", "title": "Steel and Steel Products (Quality Control) "
         "Order, 2024", "issued": "2024-08-29", "published": PUBLISHED, "in_force_from": PUBLISHED,
         "summary": "Makes BIS certification (ISI mark, Scheme-I licence) compulsory for 151 steel products in "
                    "Schedule 1, each with a test certificate per consignment; exports made to a foreign buyer's "
                    "specification are exempt. Breaches are punishable under section 29 of the BIS Act 2016. "
                    "Supersedes S.O. 574(E).", "source_id": SRC},
        {"id": "reg:SO-574E-2024", "kind": "order", "number": "S.O. 574(E)",
         "title": "Steel and Steel Products (Quality Control) Order, 2024 (superseded)", "issued": "2024-02-05",
         "published": "2024-02-08", "in_force_from": "",
         "summary": "Earlier steel QCO with 145 entries, superseded by S.O. 3716(E) on 30 August 2024.",
         "source_id": "src:SO-574E-2024-Steel-QCO"},
        {"id": "reg:SO-5134E-2025", "kind": "amendment_order", "number": "S.O. 5134(E)",
         "title": "Steel and Steel Products (Quality Control) Amendment Order, 2025", "issued": "2025-11-20",
         "published": "2025-11-20", "in_force_from": "2025-11-20",
         "summary": "Suspends 42 Schedule 1 entries for 3 years (to 20 Nov 2028) and 13 entries for 1 year (to "
                    "20 Nov 2026, now lapsed). IS 1786, IS 2062 and IS 432 (Part 1) are not affected.",
         "source_id": "src:SO-5134E-2025-Steel-QCO-Amendment"},
        {"id": "reg:SO-3300E-2026", "kind": "amendment_order", "number": "S.O. 3300(E)",
         "title": "Steel and Steel Products (Quality Control) Amendment Order, 2026", "issued": "2026-06-20",
         "published": "2026-06-22", "in_force_from": "2026-06-22",
         "summary": "Suspends serials 23 (IS 2879) and 129 (IS 5518) for 3 years, and serials 51–53 (stainless "
                    "steel for utensils) until 31 March 2027.", "source_id": "src:SO-3300E-2026-Steel-QCO-Amendment"},
    ]
    links = [{"from_id": "reg:SO-574E-2024", "rel": "SUPERSEDED_BY", "to_id": REG, "valid_from": PUBLISHED,
              "valid_until": "", "source_id": SRC, "clause": "Preamble", "note": ""}]
    for reg, serials, start, until, words, clause in DEFERRALS:
        src = next(r["source_id"] for r in regs if r["id"] == reg)
        for s in serials:
            links.append({"from_id": reg, "rel": "DEFERS", "to_id": f"item:SO-3716E-2024:{s}", "valid_from": start,
                          "valid_until": until, "source_id": src, "clause": clause, "note": words})
    write_folder("steel-qco", {"regulations": regs, "regulation_items": items, "links": links})
    print("wrote steel-qco:", len(items), "items,", len(links) - 1, "deferrals")


if __name__ == "__main__":
    main()
