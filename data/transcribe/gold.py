"""Transcription of IS 1417:2016 (gold fineness and hallmark marking) with Amendments 1–3 (dataset step 5, D-49).

Claude typed the tables as printed; amendments applied with history (D-48); pages looked up with `page_of`.
Run from the repo root:  python3 -I data/transcribe/gold.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import page_of, req, write_folder  # noqa: E402

F = "IS-1417-2016"
STD = f"std:{F}"
SRC = f"src:{F}"
A1, A2, A3 = (f"amd:{F}:A{n}" for n in (1, 2, 3))
SA1, SA2, SA3 = (f"src:{F}-A{n}" for n in (1, 2, 3))
TM_ASSAY = "tm:IS-1418:fire_assay"

# Clause 4.1 as substituted by A2 (July 2025): grade, minimum fineness (ppt), approximate karat, added by
GRADES = [
    ("24KF", 999, None, ""), ("24KS", 995, None, ""), ("23K", 958, 23, A1), ("22K", 916, 22, ""),
    ("20K", 833, 20, A1), ("18K", 750, 18, ""), ("14K", 585, 14, ""), ("9K", 375, 9, A2),
]
GRADE_TEXT = {
    "24KF": "Fine gold, at least 99.9% pure. Only for bullion and coins, not for jewellery.",
    "24KS": "Standard gold, at least 99.5% pure. Used for bullion, coins and some jewellery/artefacts.",
    "23K": "At least 95.8% gold.",
    "22K": "At least 91.6% gold; the most common grade for Indian jewellery.",
    "20K": "At least 83.3% gold.",
    "18K": "At least 75.0% gold; common for studded and diamond jewellery.",
    "14K": "At least 58.5% gold.",
    "9K": "At least 37.5% gold; added in July 2025.",
}
HISTORY_2016 = {
    "24KF": "2016 text called this 'Fine gold' (999).", "24KS": "2016 text called this 'Standard gold' (995).",
    "22K": "2016 text listed this as grade 916.6 (fineness 916, 22 carat).",
    "23K": "Not in the 2016 text (958 had been deleted); restored by A1 (2021).",
    "20K": "Not in the 2016 text (833 had been deleted); restored by A1 (2021).",
    "9K": "Not in the 2016 text (375 had been deleted); restored by A2 (2025).",
}


def code(g):
    return g.replace("K", " K").replace(" KF", " KF").replace(" KS", " KS")


def main():
    gpage = page_of(SA2, "Grade/Designations")
    grades, rows = [], []

    def add(key, *, grade=None, source=SRC, page=None, find=None, **kw):
        if page is None:
            page = page_of(source, find)
        rows.append(req(STD, f"req:{F}:{grade or '-general'}:{key}",
                        grade_id=f"grade:{F}:{grade}" if grade else "", source=source, page=page, **kw))

    for g, ppt, karat, added in GRADES:
        grades.append({"id": f"grade:{F}:{g}", "standard_id": STD, "code": code(g), "plain_description": GRADE_TEXT[g],
                       "added_by": added, "status": "current", "source_id": SA2, "page": str(gpage), "clause": "4.1"})
        add("fineness_min", grade=g, group="purity", metric="fineness", label="Minimum fineness (gold content)",
            limit="min", value=ppt, unit="ppt",
            original=f"{code(g)}: Declared Minimum Fineness {ppt} ppt", amended_by=A2,
            history=HISTORY_2016.get(g, ""), tm=TM_ASSAY, source=SA2, page=gpage, clause="4.1",
            condition="Bullion and coins only; not allowed for jewellery or artefacts" if g == "24KF" else "")
        if karat:
            add("karat", grade=g, group="purity", metric="karat", label="Purity in karat (approximate)",
                limit="exact", value=karat, unit="K", original=f"{code(g)}: Purity in Karat (K) (Approximate) {karat}",
                condition="Approximate, for easy identification by consumers", amended_by=A2, source=SA2,
                page=gpage, clause="4.1")

    add("no_negative_tolerance", group="purity", metric="negative_tolerance", label="Allowed shortfall in gold content",
        limit="max", value=0, unit="ppt",
        original="No negative tolerance shall be allowed on the gold content of gold jewellery/artefact, bullion, "
                 "and coin", condition="When first tested for hallmarking", tm=TM_ASSAY, clause="5.4",
        note="The value 0 encodes 'no negative tolerance'; the text has no numeral, so the number check cannot match it.",
        find="No negative tolerance")
    add("retest_tolerance", group="purity", metric="negative_tolerance",
        label="Allowed shortfall when re-testing hallmarked jewellery", limit="max", value=2, unit="ppt",
        original="In case of testing of the hallmarked jewellery/artefact, a negative tolerance of maximum 2 ppt is "
                 "permitted", condition="Re-test of an already hallmarked article (e.g. a consumer complaint)",
        tm=TM_ASSAY, clause="5.5", find="negative tolerance of maximum 2 ppt")
    add("conformity_rule", group="purity", metric="conformity_rule", label="How the result is decided",
        limit="text", original="the mean value of the duplicate determinations as per IS 1418 shall be used",
        tm=TM_ASSAY, clause="5.6", find="mean value of the duplicate")
    add("sampling_share", group="sampling", metric="sampling_share", label="Share of articles sampled", limit="min",
        value=10, unit="%",
        original="the sample should be taken from 10 percent of the jewellery/artefacts selected at random",
        condition="Jewellery of the same design and quality; otherwise every article is sampled", clause="5.2",
        find="10 percent of the jewellery")
    add("harmful_metals", group="purity", metric="harmful_metals", label="Cadmium and certain platinum-group metals",
        limit="text",
        original="Gold alloys used for manufacturing gold jewellery/artefacts shall be free from cadmium, iridium, "
                 "ruthenium and osmium. ... Clauses 4.1.1 a) and 4.1.1 b) shall be in abeyance till XRF test method "
                 "is established.",
        condition="Not yet enforced: in abeyance until a standard XRF test method exists", amended_by=A1,
        history="2016 text: cadmium at most 0.02% and each platinum-group metal at most 0.05%.", source=SA1,
        page=page_of(SA1, "free from cadmium, iridium"), clause="4.1.1")
    add("solder", group="purity", metric="solder", label="Solder used in jewellery", limit="text",
        original="Solders ... shall be of the same fineness as that of the jewellery/artefacts ... they are free "
                 "from cadmium", amended_by=A1, history="2016 text allowed cadmium up to the 4.1.1 limit.",
        clause="5.1", find="Solders used for the manufacture")
    add("marking_jewellery", group="marking", metric="hallmark_content", label="What a hallmark on jewellery shows",
        limit="text",
        original="1) BIS standard mark, 2) Grade/designation and its declared minimum fineness in ppt, and "
                 "3) 'Unique alphanumeric ID' of the article issued by the assaying and hallmarking center",
        condition="In that order; marked only by BIS-recognised assaying and hallmarking centres", amended_by=A1,
        history="2016 text: BIS mark, purity in carat and fineness, assay centre's mark, jeweller's mark.",
        source=SA1, page=page_of(SA1, "Unique alphanumeric ID"), clause="6.1 a)")
    add("marking_bullion", group="marking", metric="hallmark_content", label="What a hallmark on bullion and coins shows",
        limit="text",
        original="1) BIS Standard Mark; 2) Fineness; 3) Name/Identification of the manufacturer; and 4) Serial Number",
        condition="For coins the serial number may be on the packaging", clause="6.1 b)",
        find="Hallmarked gold bullion and gold coins")
    add("marking_durable", group="marking", metric="marking_durability", label="Marking quality", limit="text",
        original="Marking shall be legible and durable. Marking shall be done on all parts which can be easily "
                 "removed or replaced.", clause="6.1.2–6.1.3", find="Marking shall be legible and durable")
    add("not_hallmarkable", group="marking", metric="not_hallmarkable", label="Articles that must not be hallmarked",
        limit="text",
        original="a) not assayed by a BIS recognized assaying and hallmarking centre; b) fails to comply with "
                 "declared fineness and caratage; c) not solid, or hollow and filled with base metal, cement, lac or "
                 "other foreign substance, unless the gold weight is declared and marked; d) physically impossible "
                 "to stamp", clause="6.2", find="on which hallmarking shall")
    add("coin_definition", group="scope", metric="coin_definition", label="What counts as a gold coin", limit="text",
        original="A gold coin ... is a flat sheet of '24 KF' fine grade gold of any shape and size having no value of "
                 "legal tender and manufactured only by mints/refinery. Anything of similar shape and purity less "
                 "than 24 KF shall be treated as an artefact.",
        amended_by=A3, history="A2 (2025) allowed 24 KS or 24 KF coins.", source=SA3, page=1, clause="3.9")
    add("artefact_scope", group="scope", metric="artefact_scope", label="What counts as an artefact", limit="text",
        original="Artefacts cover medallions, utensils and any article of gold. 'Watches' and 'Pens' made of "
                 "gold/gold alloys do not fall under the purview of Artefacts.",
        amended_by=A2, history="A1 (2021) excluded watches and pens; A2 (2025) added 'any article of gold'.",
        source=SA2, page=1, clause="1.2 Notes")

    std = {"id": STD, "is_number": "IS 1417", "part": "", "year": "2016",
           "title": "Gold and gold alloys, jewellery/artefacts — Fineness and marking — Specification",
           "plain_name": "Gold purity grades and hallmarking (22K, 18K, ...)", "category": "gold",
           "kind": "product", "status": "current",
           "summary": "The Indian Standard behind gold hallmarking. It defines the purity grades (24KF, 24KS, 23K, "
                      "22K, 20K, 18K, 14K and 9K) by minimum fineness in parts per thousand, allows no shortfall "
                      "when gold is first tested and at most 2 ppt when hallmarked jewellery is re-tested, and "
                      "says what a hallmark shows: the BIS mark, the grade with its fineness, and the article's "
                      "unique ID (HUID). Amended in 2021, 2025 and 2026.",
           "source_id": SRC}
    amd = [
        {"id": A1, "standard_id": STD, "number": "1", "issued": "2021-07", "source_id": SA1,
         "summary": "Renames grades (24 KF, 24 KS, 22 K ...) and restores 23 K and 20 K; hallmark becomes BIS mark + "
                    "grade/fineness + unique alphanumeric ID; jewellery alloys and solders must be free of cadmium, "
                    "iridium, ruthenium and osmium (in abeyance until an XRF method exists); watches and pens are "
                    "not artefacts."},
        {"id": A2, "standard_id": STD, "number": "2", "issued": "2025-07", "source_id": SA2,
         "summary": "Adds 9 K (375); 'carat' becomes 'karat'; defines gold coin and hallmark; artefacts include any "
                    "article of gold; hallmarking now under the BIS Act 2016."},
        {"id": A3, "standard_id": STD, "number": "3", "issued": "2026-08", "source_id": SA3,
         "summary": "Gold coins must be 24 KF (lower purity in coin shape counts as an artefact); deletes clause "
                    "6.2.1 of this standard, which said articles under 2 g may be hallmarked. This does not change "
                    "the Hallmarking Order 2020: articles under 2 g remain exempt from mandatory hallmarking."},
    ]
    tms = [{"id": TM_ASSAY, "standard_id": "", "title": "Fire assay (cupellation) of gold (IS 1418)",
            "plain_summary": "The laboratory method used to measure gold content in parts per thousand. Samples are "
                             "assayed in duplicate and the mean decides whether the article meets its declared "
                             "fineness.",
            "source_id": SRC, "page": str(page_of(SRC, "assayed in accordance with IS 1418")), "clause": "5.3"}]
    write_folder(F, {"standards": [std], "grades": grades, "requirements": rows, "amendments": amd,
                     "test_methods": tms})
    print("wrote", F)


if __name__ == "__main__":
    main()
