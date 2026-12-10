"""Cement (Quality Control) Order, 2003 — S.O. 191(E) (D-62).

The PDF is a 4-page scan with no text layer; Claude transcribed it from the page images (rendered with macOS
`sips`), so pages are typed and the number check cannot confirm them: every row carries a review note.
Only the 2003 original was supplied; later amendments may have changed the list of cement varieties.
Run from the repo root:  python3 -I data/transcribe/cement_qco.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import num, write_folder  # noqa: E402

REG, SRC = "reg:SO-191E-2003", "src:SO-191E-2003-Cement-QCO"
SCAN = "Scan without text; transcribed from the page image. Only the 2003 original is in our sources, so later " \
       "amendments may have changed this (D-62)."

# Clause 2(d): varieties named in the definition of "cement" (pages 1–2), with the standards we hold
VARIETIES = [
    ("Blast furnace slag cement", "std:IS-455-2015"),
    ("Portland pozzolana cement", "std:IS-1489-1-2015"),
    ("Rapid hardening Portland cement", ""),
    ("White Portland cement", "std:IS-8042-2015"),
    ("Hydrophobic Portland cement", ""),
    ("Ordinary Portland cement", "std:IS-269-2015"),
    ("Low heat Portland cement", ""),
    ("High strength ordinary Portland cement", "std:IS-269-2015"),
    ("Cement used for the manufacture of railway sleepers", "std:IS-269-2015"),
    ("Masonry cement", ""),
    ("Oil well cement", ""),
    ("Super sulphated cement", ""),
]


def prov(key, *, topic, rule, original, clause, page, value=None, unit="", condition=""):
    return {"id": f"prov:SO-191E-2003:{key}", "regulation_id": REG, "topic": topic, "plain_rule": rule,
            "original_text": original, "value": num(value), "unit": unit, "condition": condition, "amended_by": "",
            "history": "", "clause": clause, "source_id": SRC, "page": str(page), "confidence": "law",
            "review": "flagged", "review_note": SCAN}


def main():
    items = []
    for i, (name, std) in enumerate(VARIETIES, 1):
        note = SCAN
        if name.startswith("Portland pozzolana"):
            note += " Both IS 1489 parts (fly ash and calcined clay) are PPC; Part 2 is linked in links.csv."
        if name.startswith("High strength"):
            note += " 'High strength ordinary Portland cement' corresponds to the 43 and 53 grades now in IS 269."
        items.append({"id": f"item:SO-191E-2003:{i}", "regulation_id": REG, "serial": str(i), "is_number": "",
                      "product": name, "standard_ref": std, "hs_codes": "", "exclusions": "",
                      "in_force_from": "2003-02-17", "in_force_text": "on the date of its publication in the "
                      "Official Gazette", "source_id": SRC, "page": "1" if i <= 7 else "2", "review": "flagged",
                      "review_note": note})
    rows = [
        prov("scope", topic="Which cement needs the ISI mark",
             rule="Every variety of cement made or sold in India must meet its BIS standard and carry the ISI mark; "
                  "the order names 12 varieties and the government can add more by notification.",
             original="\"cement\" means any variety of cement manufactured or sold in India and includes blast furnace "
                      "slag cement, portland pozzolana cement, ... super sulphated cement or any other variety of "
                      "cement which the Central Government may, by notification in the Official Gazette, specify",
             clause="2(d)", page=1,
             condition="Composite cement (IS 16415), sulphate resisting cement (IS 12330) and calcined clay limestone "
                       "cement (IS 18189) are not named in the 2003 text"),
        prov("no_sale_without_isi", topic="Which cement needs the ISI mark",
             rule="Nobody may make, store for sale, sell or distribute cement that does not meet its standard and "
                  "does not bear the ISI mark.",
             original="No person shall himself or by any person on his behalf, manufacture or store for sale, sell or "
                      "distribute cement which does not conform to the Specified Standard and which do not bear the "
                      "Standard Mark", clause="3(1)", page=2),
        prov("temporary_permit", topic="Which cement needs the ISI mark", value=150, unit="days",
             rule="The government may allow cement without the ISI mark for up to 150 days while the maker's BIS "
                  "licence is pending.",
             original="permit any person to manufacture or store for sale, or sell or distribute cement without "
                      "Standard Mark for a period of not exceeding one hundred and fifty days", clause="3(1) proviso",
             page=2),
        prov("export_exemption", topic="Which cement needs the ISI mark",
             rule="Cement made for export to overseas standards or the buyer's specification can be exempted on "
                  "application.",
             original="grant exemption from Standard Mark, if it is satisfied that the cement manufactured and "
                      "dispatched is for export purpose", clause="3(1) second proviso", page=3),
        prov("destroy_non_conforming", topic="Non-conforming cement", value=1, unit="month",
             rule="Cement that does not meet its standard must be destroyed within a month.",
             original="The cement which do not conform to the Specified Standard shall be destroyed immediately "
                      "within a month.", clause="3(2)", page=3),
        prov("licence_application", topic="Getting BIS certification (business)", value=45, unit="days",
             rule="Existing makers had to apply for a BIS licence within 45 days of the order; a new maker must apply "
                  "before starting production.",
             original="the manufacturer of cement shall make an application to the Bureau for obtaining licence for "
                      "use of the Standard Mark within forty five days of the issue of this Order ... he shall make an "
                      "application to the Bureau before the commencement of production", clause="4(1), 4(3)", page=3),
        prov("inspection_powers", topic="Enforcement",
             rule="The appointed authority can demand information and samples, inspect records and stock, and enter, "
                  "search and seize cement suspected of breaking the order.",
             original="enter and search any premises and seize cement in respect of which it has reason to believe that "
                      "a contravention of this Order has been made or the said cement is not of the prescribed standard",
             clause="5", page=4),
        prov("sample_testing", topic="Enforcement",
             rule="Samples of ISI-marked cement taken by the authority are tested in a BIS-approved laboratory.",
             original="Samples of cement bearing the Standard Mark and drawn by the Appropriate Authority ... shall be "
                      "tested in the laboratory approved by the Bureau", clause="6", page=4),
    ]
    regs = [{"id": REG, "kind": "order", "number": "S.O. 191(E)", "title": "Cement (Quality Control) Order, 2003",
             "issued": "2003-02-17", "published": "2003-02-17", "in_force_from": "2003-02-17",
             "summary": "Makes the ISI mark compulsory for cement made or sold in India (made under the BIS Act 1986, "
                        "since replaced by the 2016 Act). Only the 2003 text is in our sources; later amendments may "
                        "have added varieties such as composite cement.", "source_id": SRC}]
    links = [{"from_id": "std:IS-1489-2-2015", "rel": "COVERED_BY", "to_id": "item:SO-191E-2003:2", "valid_from": "",
              "valid_until": "", "source_id": SRC, "clause": "2(d)",
              "note": "Portland pozzolana cement; the order does not split fly ash and calcined clay PPC"}]
    write_folder("cement-qco", {"regulations": regs, "regulation_items": items, "provisions": rows, "links": links})
    print("wrote cement-qco")


if __name__ == "__main__":
    main()
