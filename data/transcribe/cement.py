"""Transcription of the cement standards and the IS 4031 test methods (dataset step 5, D-49, D-54).

Claude typed every table below as printed, with amendments applied and earlier values kept as history (D-48).
Citations (page numbers) are looked up in data/extracted by `page_of`, never typed. Run from the repo root:

    python3 -I data/transcribe/cement.py

Writes one folder per standard under data/csv/, plus `_check.json` naming the compendium pages that
`python -m friday.preprocess check` compares against (D-41 revised: compendium = cross-check only).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import page_of, req, write_folder  # noqa: E402

COMP = "src:BIS-Cement-Compendium-2025"
COMP_PAGES = {  # PDF pages of each standard's section in the compendium (printed page + 3)
    "IS-269-2015": [8, 11], "IS-1489-1-2015": [12, 14], "IS-1489-2-2015": [15, 17], "IS-455-2015": [18, 20],
    "IS-8042-2015": [21, 22], "IS-16415-2015": [23, 25], "IS-12330-1988": [35, 37], "IS-18189-2023": [44, 46],
}

TM_FINENESS = "tm:IS-4031-2:blaine"
TM_CHEM = "tm:IS-4032:chemical"
TM_TRANSVERSE = "tm:IS-4031-8:transverse"
TM_SHRINK = "tm:IS-4031-10:drying_shrinkage"
TM_LECH = "tm:IS-4031-3-1988:le_chatelier"
TM_AUTO = "tm:IS-4031-3-1988:autoclave"
TM_CONSIST = "tm:IS-4031-4-1988:consistency"
TM_SET = "tm:IS-4031-5-1988:setting"
TM_COMP = "tm:IS-4031-6-1988:compressive"

LSF_FORMULA = "LSF = (CaO − 0.7 SO3) / (2.8 SiO2 + 1.2 Al2O3 + 0.65 Fe2O3)"
IR_FORMULA = "x + 4.0 × (100 − x) / 100, where x = declared percentage of {what}"
ALKALI_FORMULA = "Na2O + 0.658 K2O"
AGES = [(72, "72 ± 1 h", "3 days"), (168, "168 ± 2 h", "7 days"), (672, "672 ± 4 h", "28 days")]


class Std:
    """Row factory for one standard: fixes standard_id and the default source."""

    def __init__(self, folder, src=None):
        self.folder = folder
        self.std = f"std:{folder}"
        self.src = src or f"src:{folder}"
        self.rows = []

    def add(self, key, *, grade=None, source=None, page=None, find=None, find_after=0, **kw):
        source = source or self.src
        if page is None:
            page = page_of(source, find, find_after)
        gid = f"grade:{self.folder}:{grade}" if grade else ""
        rid = f"req:{self.folder}:{grade or '-general'}:{key}"
        self.rows.append(req(self.std, rid, grade_id=gid, source=source, page=page, **kw))


# --------------------------------------------------------------------------- shared clauses (2015-family specs)
def common_rows(s, *, cl, annex, chem_table, phys_table, has_prestressed=True, alkali=0.6, alkali_extra=None,
                drying_shrinkage=False, strength=(16, 22, 33), strength_amd=None, fineness=225,
                fineness_note=""):
    """Rows every 2015-style cement spec shares. cl = clause numbers by role; annex = tolerance annex letter."""
    chem_p = dict(find=chem_table)
    phys_p = dict(find=phys_table)
    s.add("chloride_max", group="chemical", metric="chloride", label="Chloride", limit="max", value=0.1, unit="%",
          original="Chloride content, percent by mass, Max 0.1", tm=TM_CHEM, clause=cl["chem"], table="chemical",
          **chem_p)
    if has_prestressed:
        s.add("chloride_max_prestressed", group="chemical", metric="chloride", label="Chloride", limit="max",
              value=0.05, unit="%", original="0.05 (for prestressed structures)",
              condition="Cement for prestressed concrete", tm=TM_CHEM, clause=cl["chem"], table="chemical", **chem_p)
    s.add("alkali_recommended_max", group="chemical", metric="alkali", label="Alkali content (recommended)",
          limit="max", value=alkali, unit="%",
          original=f"use of cement with alkali content below {alkali} percent expressed as sodium oxide "
                   "(Na2O + 0.658 K2O), is recommended",
          condition="Recommendation only, when the aggregates are alkali-reactive", formula=ALKALI_FORMULA,
          tm=TM_CHEM, clause=f"{cl['chem']} Note", table="chemical", **chem_p)
    if alkali_extra:
        s.rows.append(alkali_extra)
    s.add("fineness_min", group="physical", metric="fineness", label="Fineness (Blaine specific surface)",
          limit="min", value=fineness, unit="m²/kg", original=f"Fineness, m2/kg, Min {fineness}", tm=TM_FINENESS,
          clause=cl["phys"], table="physical", note=fineness_note, **phys_p)
    s.add("soundness_le_chatelier_max", group="physical", metric="soundness_le_chatelier",
          label="Soundness, Le-Chatelier expansion", limit="max", value=10, unit="mm",
          original="By Le-Chatelier method, mm, Max 10", tm=TM_LECH, clause=cl["phys"], table="physical", **phys_p)
    s.add("soundness_autoclave_max", group="physical", metric="soundness_autoclave",
          label="Soundness, autoclave expansion", limit="max", value=0.8, unit="%",
          original="By autoclave test method, percent, Max 0.8", tm=TM_AUTO, clause=cl["phys"], table="physical",
          **phys_p)
    aerated(s, cl["phys"], phys_p)
    s.add("setting_initial_min", group="physical", metric="setting_time_initial", label="Initial setting time",
          limit="min", value=30, unit="min", original="Initial, min, Min 30", tm=TM_SET, clause=cl["phys"],
          table="physical", **phys_p)
    s.add("setting_final_max", group="physical", metric="setting_time_final", label="Final setting time",
          limit="max", value=600, unit="min", original="Final, min, Max 600", tm=TM_SET, clause=cl["phys"],
          table="physical", **phys_p)
    s.add("false_set_ratio_min", group="physical", metric="false_set_ratio", label="False-set penetration ratio",
          limit="min", value=50, unit="%",
          original="the ratio of final penetration measured after 5 min ... to the initial penetration measured "
                   "exactly after 20 s ... shall be not less than 50",
          condition="Only if the cement shows false set; setting times are then re-tested after breaking it",
          tm=TM_SET, clause=f"{cl['phys']} Note", table="physical", **phys_p)
    for (age, words, days), v in zip(AGES, strength, strict=True):
        kw = {}
        if strength_amd:
            amd, src, old = strength_amd
            kw = dict(amended_by=amd, source=src, page=1,
                      history=f"Before {amd.rsplit(':', 1)[-1]}: {old[AGES.index((age, words, days))]} MPa.")
        else:
            kw = phys_p
        s.add(f"compressive_strength_{age}h_min", group="physical", metric="compressive_strength",
              label=f"Compressive strength at {days}", limit="min", value=v, unit="MPa",
              original=f"Compressive strength, MPa: {words}, Min {v}", age=age, tm=TM_COMP, clause=cl["phys"],
              table="physical", **kw)
    s.add("strength_progressive", group="physical", metric="strength_progression",
          label="Strength must keep increasing", limit="text",
          original="the cement shall show a progressive increase in strength from the strength at 72 h",
          tm=TM_COMP, clause=f"{cl['phys']} Note", table="physical", **phys_p)
    if drying_shrinkage:
        s.add("drying_shrinkage_max", group="physical", metric="drying_shrinkage", label="Drying shrinkage",
              limit="max", value=0.15, unit="%", original="Drying shrinkage, percent, Max 0.15", tm=TM_SHRINK,
              clause=cl["phys"], table="physical", **phys_p)
    packing_rows(s, cl=cl, annex=annex)


def aerated(s, clause, where):
    s.add("soundness_le_chatelier_aerated_max", group="physical", metric="soundness_le_chatelier",
          label="Soundness, Le-Chatelier expansion after aeration", limit="max", value=5, unit="mm",
          original="The expansion of cements so aerated shall be not more than 5 mm and 0.6 percent",
          condition="Re-test after 7 days' aeration (75 mm layer, 50–80% RH), only if the first test fails",
          tm=TM_LECH, clause=f"{clause} Note", table="physical", **where)
    s.add("soundness_autoclave_aerated_max", group="physical", metric="soundness_autoclave",
          label="Soundness, autoclave expansion after aeration", limit="max", value=0.6, unit="%",
          original="The expansion of cements so aerated shall be not more than 5 mm and 0.6 percent",
          condition="Re-test after 7 days' aeration (75 mm layer, 50–80% RH), only if the first test fails",
          tm=TM_AUTO, clause=f"{clause} Note", table="physical", **where)


def packing_rows(s, *, cl, annex):
    s.add("bag_net_mass", group="packing", metric="bag_net_mass", label="Net cement per bag", limit="exact",
          value=50, unit="kg", original="The net quantity of cement per bag shall be 50 kg",
          condition="Standard bag; 25, 10, 5, 2 and 1 kg bags allowed by agreement", clause=cl["bag"],
          find="net quantity of cement per bag shall be")
    s.add("bag_shortfall_share_max", group="packing", metric="bags_short_over_2pct",
          label="Share of sampled bags more than 2% under weight", limit="max", value=5, unit="%",
          original="The number of bags in a sample showing a minus error greater than 2 percent of the specified "
                   "net quantity (50 kg) shall be not more than 5 percent of the bags in the sample",
          clause=f"{annex}-1.1", find="minus error greater than 2 percent")
    s.add("bag_shortfall_max", group="packing", metric="bag_shortfall", label="Largest allowed shortfall in any bag",
          limit="max", value=4, unit="%",
          original="the minus error in none of such bags in a sample shall exceed 4 percent of the specified net "
                   "quantity", condition="4% of 50 kg = 2 kg", clause=f"{annex}-1.1",
          find="minus error greater than 2 percent")
    s.add("truck_load_tolerance", group="packing", metric="load_tolerance", label="Tolerance on a truck/wagon load",
          limit="range", value=0, value_max=0.5, unit="%",
          original="In case of a wagon/truck load of up to 25 tonne, the overall tolerance on net quantity of "
                   "cement shall be 0 to 0.5 percent", condition="Wagon or truck loads up to 25 t",
          clause=f"{annex}-1.2", find="wagon/truck load of up to")
    s.add("best_before", group="marking", metric="best_before", label="Best-before period printed on the bag",
          limit="exact", value=3, unit="months", original="Best before date (that is, 3 months from date of packing)",
          clause=cl["marking"], find="best before date")
    s.add("marking_content", group="marking", metric="marking_content", label="What the bag must show",
          limit="text",
          original="Manufacturer's name and trade-mark; name of the cement; net quantity in kg; 'Use no Hooks'; "
                   "batch/control unit number (week, month and year of packing); best before date (3 months from "
                   "packing); that cement more than 3 months old must be tested before use; manufacturer's "
                   "address" + cl.get("marking_extra", ""),
          clause=cl["marking"], find="indelibly marked with the following")
    s.add("sampling_window", group="sampling", metric="sampling_window", label="Take samples within",
          limit="max", value=3, unit="weeks", original="The samples shall be taken within three weeks of the delivery",
          condition="Buyer's own testing; tests must start within one week of sampling", clause=cl["sampling"],
          find="samples shall be taken within three weeks")
    s.add("test_start_window", group="sampling", metric="test_start_window", label="Start tests within",
          limit="max", value=1, unit="week", original="all the tests shall be commenced within one week of sampling",
          clause=cl["sampling"], find="commenced within one week of sampling")
    s.add("independent_test_cost", group="sampling", metric="independent_test_cost",
          label="Who pays for independent tests", limit="text",
          original="the cost of the tests shall be borne (a) by the manufacturer/supplier, if the results show that "
                   "the cement does not comply ... and (b) by the purchaser, if the results show that the cement "
                   "complies", condition="Unless the order says otherwise; the supplier gives the test cement free",
          clause=cl["indep"], find="free of charge, the cement required for testing")
    s.add("retest_after_storage_bulk", group="sampling", metric="retest_after_storage",
          label="Retest before use if stored longer than", limit="max", value=6, unit="months",
          original="Cement remaining in bulk storage at the factory, prior to shipment, for more than six months "
                   "... shall be retested before use", condition="Bulk cement at the factory",
          clause=cl["rejection"], find="bulk storage at the factory")
    s.add("retest_after_storage_bags", group="sampling", metric="retest_after_storage",
          label="Retest before use if stored longer than", limit="max", value=3, unit="months",
          original="cement in bags, in local storage such as, in the hands of a vendor for more than 3 months "
                   "after completion of tests, shall be retested before use",
          condition="Bagged cement with a dealer, counted from the completion of tests", clause=cl["rejection"],
          find="bulk storage at the factory")


def manufacture_additives(s, clause, find):
    s.add("additives_max", group="composition", metric="processing_additives",
          label="Air-entraining and other additives", limit="max", value=1.0, unit="%",
          original="not more than a total of 1.0 percent of air-entraining agents or other agents",
          condition="Besides gypsum and water", clause=clause, find=find)


def homogeneity(s, clause, what):
    s.add("homogeneity_tolerance", group="composition", metric="homogeneity",
          label=f"Allowed variation from declared {what}", limit="range", value=-3, value_max=3, unit="%",
          original=f"The homogeneity of the mixture shall be guaranteed within ±3 percent of the declared {what} "
                   "addition, in the same consignment", clause=clause, find="homogeneity of the mixture")


STD_COMMON_CL = dict(chem="6", phys="7", bag="10.1.1", marking="11.1", sampling="12.1.1", indep="13.2.2",
                     rejection="14.2")


def amendments_rows(folder, items):
    return [{"id": f"amd:{folder}:A{n}", "standard_id": f"std:{folder}", "number": str(n), "issued": issued,
             "summary": summary, "source_id": src} for n, issued, summary, src in items]


def standard_row(folder, *, is_number, part, year, title, plain, summary, kind="product"):
    return {"id": f"std:{folder}", "is_number": is_number, "part": part, "year": str(year), "title": title,
            "plain_name": plain, "category": "cement", "kind": kind, "status": "current", "summary": summary,
            "source_id": f"src:{folder}"}


# =========================================================================== IS 269:2015 OPC
def is_269():
    f = "IS-269-2015"
    s = Std(f)
    a1 = f"amd:{f}:A1"
    sa1 = f"src:{f}-A1"
    grades = ["OPC33", "OPC43", "OPC43S", "OPC53", "OPC53S"]
    gtext = {
        "OPC33": "Lowest-strength OPC: at least 33 MPa at 28 days (and at most 48).",
        "OPC43": "General-purpose OPC: at least 43 MPa at 28 days (and at most 58).",
        "OPC43S": "43-grade OPC for railway concrete sleepers, with stricter fineness, chemistry and setting.",
        "OPC53": "High-strength OPC: at least 53 MPa at 28 days.",
        "OPC53S": "53-grade OPC for railway concrete sleepers, with stricter fineness, chemistry and setting.",
    }
    gpage = page_of(s.src, "4 CLASSIFICATION")
    grade_rows = [{"id": f"grade:{f}:{g}", "standard_id": s.std, "code": g.replace("OPC", "OPC "),
                   "plain_description": gtext[g], "added_by": "", "status": "current", "source_id": s.src,
                   "page": str(gpage), "clause": "4"} for g in grades]
    chem = dict(find="Table 2 Chemical Requirements for Ordinary Portland Cement")
    phys = dict(find="Table 3 Physical Requirements for Ordinary Portland Cement")

    def per_grade(key, vals, **kw):
        for g, v in zip(grades, vals, strict=True):
            if v is None:
                continue
            extra = {}
            if isinstance(v, tuple):  # (value, amendment-history)
                v, hist = v
                extra = dict(amended_by=a1, history=hist, source=sa1, page=1)
            else:
                extra = dict(**(chem if kw["group"] == "chemical" else phys))
            orig = kw.pop("orig_fmt")
            s.add(key, grade=g, value=v, original=orig.format(v=v, g=g.replace("OPC", "OPC ")), **kw, **extra)
            kw["orig_fmt"] = orig

    for g, lo in zip(grades, [0.66, 0.66, 0.80, 0.80, 0.80], strict=True):
        s.add("lime_saturation_factor", grade=g, group="chemical", metric="lime_saturation_factor",
              label="Lime saturation factor", limit="range", value=lo, value_max=1.02, unit="ratio",
              original=f"Ratio of percentage of lime to percentages of silica, alumina and iron oxide: {lo:.2f} – 1.02",
              formula=LSF_FORMULA, tm=TM_CHEM, clause="6", table="Table 2", **chem)
    per_grade("alumina_iron_ratio_min", [0.66] * 5, group="chemical", metric="alumina_iron_ratio",
              label="Alumina / iron oxide ratio", limit="min", unit="ratio",
              orig_fmt="Ratio of percentage of alumina to that of iron oxide, Min {v}", tm=TM_CHEM, clause="6",
              table="Table 2")
    per_grade("insoluble_residue_max", [5.0, 5.0, 2.0, 5.0, 2.0], group="chemical", metric="insoluble_residue",
              label="Insoluble residue", limit="max", unit="%", orig_fmt="Insoluble residue, percent by mass, Max {v}",
              tm=TM_CHEM, clause="6", table="Table 2")
    per_grade("magnesia_max", [6.0, 6.0, 5.0, 6.0, 5.0], group="chemical", metric="magnesia", label="Magnesia (MgO)",
              limit="max", unit="%", orig_fmt="Magnesia, percent by mass, Max {v}", tm=TM_CHEM, clause="6",
              table="Table 2")
    so3_hist = "Before A1 (2023): 3.5."
    per_grade("sulphate_max", [3.5, 3.5, (3.3, so3_hist), 3.5, (3.3, so3_hist)], group="chemical",
              metric="sulphuric_anhydride", label="Sulphate (SO3)", limit="max", unit="%",
              orig_fmt="Total sulphur content calculated as sulphuric anhydride (SO3), percent by mass, Max {v}",
              tm=TM_CHEM, clause="6", table="Table 2")
    per_grade("loss_on_ignition_max", [5.0, 5.0, 4.0, 4.0, 4.0], group="chemical", metric="loss_on_ignition",
              label="Loss on ignition", limit="max", unit="%", orig_fmt="Loss on ignition, percent by mass, Max {v}",
              tm=TM_CHEM, clause="6", table="Table 2")
    for g in ("OPC43S", "OPC53S"):
        s.add("c3a_max", grade=g, group="chemical", metric="tricalcium_aluminate", label="Tricalcium aluminate (C3A)",
              limit="max", value=9.0, unit="%",
              original="Tricalcium aluminate content, percent by mass, Max 10.0 / 9.0 (for OPC 43S and 53S)",
              condition="Railway sleeper cement", formula="C3A = 2.65 Al2O3 − 1.69 Fe2O3", amended_by=a1,
              history="Before A1 (2023): 10.0.", tm=TM_CHEM, source=sa1, page=1, clause="6 Note 2",
              table="Table 2", review="flagged",
              note="A1 prints '10.0' and '9.0 (for OPC 43S and for 53S)' together; the compendium shows the same. "
                   "Stored as 9.0 for the sleeper grades; it is unclear what the remaining 10.0 applies to.")
        s.add("c3s_min", grade=g, group="chemical", metric="tricalcium_silicate", label="Tricalcium silicate (C3S)",
              limit="min", value=45.0, unit="%", original="Tricalcium silicate, percent by mass, Min : 45.0",
              condition="Railway sleeper cement",
              formula="C3S = 4.07 CaO − 7.60 SiO2 − 6.72 Al2O3 − 1.43 Fe2O3 − 2.85 SO3", tm=TM_CHEM, clause="6 Note 2",
              table="Table 2", **chem)

    per_grade("fineness_min", [225, 225, 370, 225, 370], group="physical", metric="fineness",
              label="Fineness (Blaine specific surface)", limit="min", unit="m²/kg", orig_fmt="Fineness, m2/kg, Min {v}",
              tm=TM_FINENESS, clause="7", table="Table 3")
    per_grade("soundness_le_chatelier_max", [10, 10, 5, 10, 5], group="physical", metric="soundness_le_chatelier",
              label="Soundness, Le-Chatelier expansion", limit="max", unit="mm",
              orig_fmt="By Le-Chatelier method, mm, Max {v}", tm=TM_LECH, clause="7", table="Table 3")
    per_grade("soundness_autoclave_max", [0.8] * 5, group="physical", metric="soundness_autoclave",
              label="Soundness, autoclave expansion", limit="max", unit="%",
              orig_fmt="By autoclave test method, percent, Max {v}", tm=TM_AUTO, clause="7", table="Table 3")
    set_hist = "Before A1 (2023): 60 min."
    per_grade("setting_initial_min", [30, 30, (120, set_hist), 30, (120, set_hist)], group="physical",
              metric="setting_time_initial", label="Initial setting time", limit="min", unit="min",
              orig_fmt="Setting time, Initial, min, Min {v}", tm=TM_SET, clause="7", table="Table 3")
    per_grade("setting_final_max", [600] * 5, group="physical", metric="setting_time_final", label="Final setting time",
              limit="max", unit="min", orig_fmt="Setting time, Final, min, Max {v}", tm=TM_SET, clause="7",
              table="Table 3")
    for (age, words, days), vals in zip(AGES, [[16, 23, 23, 27, 27], [22, 33, 37.5, 37, 37.5],
                                               [33, 43, 43, 53, 53]], strict=True):
        per_grade(f"compressive_strength_{age}h_min", vals, group="physical", metric="compressive_strength",
                  label=f"Compressive strength at {days}", limit="min", unit="MPa", age=age,
                  orig_fmt=f"Compressive strength, MPa: {words}, Min {{v}}", tm=TM_COMP, clause="7", table="Table 3")
    per_grade("compressive_strength_672h_max", [48, 58, None, None, None], group="physical",
              metric="compressive_strength", label="Compressive strength at 28 days", limit="max", unit="MPa", age=672,
              orig_fmt="Compressive strength, MPa: 672 ± 4 h, Max {v}", tm=TM_COMP, clause="7", table="Table 3")
    aerated(s, "7", phys)
    s.add("soundness_le_chatelier_unaerated_sleeper", group="physical", metric="soundness_le_chatelier",
          label="Soundness, Le-Chatelier expansion (unaerated)", limit="max", value=5, unit="mm",
          original="For OPC 43S and OPC 53S, the requirement of soundness of unaerated cement shall be maximum "
                   "expansion of 5 mm", condition="OPC 43S and OPC 53S", tm=TM_LECH, clause="7 Note 1",
          table="Table 3", **phys)
    s.add("false_set_ratio_min", group="physical", metric="false_set_ratio", label="False-set penetration ratio",
          limit="min", value=50, unit="%",
          original="the ratio of final penetration measured after 5 min ... to the initial penetration measured "
                   "exactly after 20 s ... shall be not less than 50",
          condition="Only if the cement shows false set", tm=TM_SET, clause="7 Note 2", table="Table 3", **phys)
    s.add("strength_progressive", group="physical", metric="strength_progression",
          label="Strength must keep increasing", limit="text",
          original="the cement shall show a progressive increase in strength from the strength at 72 h", tm=TM_COMP,
          clause="7 Note 4", table="Table 3", **phys)
    s.add("chloride_max", group="chemical", metric="chloride", label="Chloride", limit="max", value=0.1, unit="%",
          original="Chloride content, percent by mass, Max 0.1", tm=TM_CHEM, clause="6", table="Table 2", **chem)
    s.add("chloride_max_prestressed", group="chemical", metric="chloride", label="Chloride", limit="max", value=0.05,
          unit="%", original="0.05 (for prestressed structures)", condition="Cement for prestressed concrete",
          tm=TM_CHEM, clause="6", table="Table 2", **chem)
    s.add("alkali_recommended_max", group="chemical", metric="alkali", label="Alkali content (recommended)",
          limit="max", value=0.6, unit="%",
          original="the use of cement with alkali content below 0.6 percent expressed as sodium oxide "
                   "(Na2O + 0.658 K2O), is recommended",
          condition="Recommendation only, when the aggregates are alkali-reactive", formula=ALKALI_FORMULA,
          tm=TM_CHEM, clause="6 Note 1", table="Table 2", **chem)
    manufacture_additives(s, "5.1", "not more than a total of 1.0 percent")
    s.add("performance_improver_each_max", group="composition", metric="performance_improver",
          label="Each performance improver (e.g. fly ash, slag, limestone)", limit="max", value=5, unit="%",
          original="Percentage Addition by Mass: 5 (for each listed performance improver)",
          condition="Fly ash, granulated slag, silica fume, limestone, rice husk ash, metakaolin, copper slag, "
                    "steel slag, lead-zinc slag, spent FCC catalyst, GGBS (GGBS added by A1, 2023)",
          clause="5.1.1", table="Table 1", find="Table 1 Performance Improvers")
    s.add("performance_improver_total_max", group="composition", metric="performance_improver_total",
          label="All performance improvers together", limit="max", value=5, unit="%",
          original="If a combination of above performance improvers is added, the maximum limit of total addition "
                   "shall be 5 percent", condition="Includes the 1.0 percent processing additives",
          clause="5.1.1", find="maximum limit of total addition")
    packing_rows(s, cl=dict(STD_COMMON_CL, marking_extra="; type and percentage of performance improvers added"),
                 annex="B")
    s.rows.append(req(s.std, f"req:{f}:-general:bag_types", group="packing", metric="bag_types",
                      label="Allowed bag types", limit="text",
                      original="Multi-wall paper sacks (IS 11761); HDPE/PP woven sacks (IS 11652); PP woven laminated "
                               "block bottom valve sacks (IS 16709); jute synthetic union bags (IS 12174); any other "
                               "approved composite bag",
                      amended_by=a1, history="Before A1 (2023) jute sacking bags (IS 2580) and light-weight jute "
                      "bags (IS 12154) were also allowed.", source=sa1, page=1, clause="10.1"))
    std = standard_row(f, is_number="IS 269", part="", year=2015, title="Ordinary Portland cement — Specification",
                       plain="OPC (ordinary Portland cement), grades 33, 43, 53 and sleeper grades",
                       summary="The Indian Standard for ordinary Portland cement (OPC), the most common cement. It "
                               "sets five grades (OPC 33, 43, 53 and the railway-sleeper grades 43S and 53S) with "
                               "their chemistry, fineness, soundness, setting times and 3-, 7- and 28-day strengths, "
                               "plus bagging, marking (best before 3 months) and testing rules. Amendment 1 (2023) "
                               "tightened the sleeper grades and changed the allowed bags.")
    amd = amendments_rows(f, [(1, "2023-05", "Adds ground granulated blast furnace slag as a performance improver; "
                               "drops jute bags and adds PP block-bottom valve sacks; SO3 max 3.3% and initial setting "
                               "time at least 120 min for OPC 43S/53S; sleeper C3A max 9.0%.", sa1)])
    write_folder(f, {"standards": [std], "grades": grade_rows, "requirements": s.rows, "amendments": amd},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 455:2015 PSC
def is_455():
    f = "IS-455-2015"
    s = Std(f)
    a1 = f"amd:{f}:A1"
    s.add("slag_content", group="composition", metric="slag_content", label="Granulated slag in the cement",
          limit="range", value=25, value_max=70, unit="%",
          original="The granulated slag constituent shall not be less than 25 percent and not more than 70 percent "
                   "by mass of Portland slag cement", clause="5", find="not be less than 25 percent and not more than 70")
    homogeneity(s, "5", "slag")
    manufacture_additives(s, "5", "not more than a total of 1.0 percent")
    chem = dict(find="Table 1 Chemical Requirements for Portland Slag Cement")
    for key, metric, label, v, orig in [
        ("insoluble_residue_max", "insoluble_residue", "Insoluble residue", 4.0, "Insoluble residue, percent by mass, Max 4.0"),
        ("magnesia_max", "magnesia", "Magnesia (MgO)", 10.0, "Magnesia, percent by mass, Max 10.0"),
        ("sulphate_max", "sulphuric_anhydride", "Sulphate (SO3)", 3.5,
         "Total sulphur content calculated as sulphuric anhydride (SO3), percent by mass, Max 3.5"),
        ("sulphide_sulphur_max", "sulphide_sulphur", "Sulphide sulphur (S)", 1.5, "Sulphide sulphur (S), Max 1.5"),
        ("loss_on_ignition_max", "loss_on_ignition", "Loss on ignition", 5.0, "Loss on ignition, percent by mass, Max 5.0"),
    ]:
        s.add(key, group="chemical", metric=metric, label=label, limit="max", value=v, unit="%", original=orig,
              tm=TM_CHEM, clause="6", table="Table 1", **chem)
    alk = req(s.std, f"req:{f}:-general:alkali_recommended_max_high_slag", group="chemical", metric="alkali",
              label="Alkali content (recommended)", limit="max", value=0.9, unit="%",
              original="in the case of cement having a minimum slag content of 50 percent, a maximum alkali content "
                       "of 0.9 percent, expressed as sodium oxide (Na2O+ 0.658 K2O) is recommended",
              condition="Cement with at least 50% slag, when the aggregates are alkali-reactive (recommendation)",
              formula=ALKALI_FORMULA, amended_by=a1, tm=TM_CHEM, source=f"src:{f}-A1", page=1, clause="6 Note")
    common_rows(s, cl=STD_COMMON_CL | {"marking_extra": "; percentage of slag added"}, annex="B",
                chem_table=chem["find"], phys_table="Table 2 Physical Requirements for Portland Slag Cement",
                alkali_extra=alk)
    std = standard_row(f, is_number="IS 455", part="", year=2015, title="Portland slag cement — Specification",
                       plain="PSC (Portland slag cement)",
                       summary="The Indian Standard for Portland slag cement (PSC): Portland clinker or OPC with 25–70% "
                               "granulated blast-furnace slag. It sets the slag share, chemistry, fineness, soundness, "
                               "setting times and 3-, 7- and 28-day strengths (16/22/33 MPa), plus bagging, marking "
                               "and testing rules.")
    amd = amendments_rows(f, [
        (1, "2018-06", "Recommends at most 0.9% alkali for cement with at least 50% slag (reactive aggregates).",
         f"src:{f}-A1"),
        (2, "2023-05", "Allows ground granulated blast furnace slag per IS 16714 for blending; drops jute bags and "
                       "adds PP block-bottom valve sacks.", f"src:{f}-A2"),
    ])
    write_folder(f, {"standards": [std], "requirements": s.rows, "amendments": amd},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 1489 Parts 1 and 2:2015 PPC
def is_1489(part):
    f = f"IS-1489-{part}-2015"
    s = Std(f)
    what = "fly ash" if part == 1 else "pozzolana"
    lo, hi = (15, 35) if part == 1 else (10, 25)
    s.add("pozzolana_content", group="composition", metric="pozzolana_content",
          label="Fly ash in the cement" if part == 1 else "Pozzolana (calcined clay, or clay + fly ash) in the cement",
          limit="range", value=lo, value_max=hi, unit="%",
          original=f"The {'fly ash' if part == 1 else 'total pozzolana'} constituent shall not be less than {lo} "
                   f"percent and not more than {hi} percent by mass of Portland pozzolana cement",
          clause="5", find=f"not be less than {lo} percent and not more than {hi}"
          if part == 1 else f"not be less than {lo} percent and not more than {hi}")
    homogeneity(s, "5", what)
    manufacture_additives(s, "5", "not more than a total of 1.0 percent")
    chem = dict(find="Table 1 Chemical Requirements for Portland")
    s.add("insoluble_residue_max", group="chemical", metric="insoluble_residue", label="Insoluble residue",
          limit="text", original=f"Insoluble residue, percent by mass, Max: x + 4.0(100 − x)/100",
          formula=IR_FORMULA.format(what=what), condition="Depends on the declared " + what + " content",
          tm=TM_CHEM, clause="6", table="Table 1", **chem)
    s.add("insoluble_residue_min", group="chemical", metric="insoluble_residue", label="Insoluble residue",
          limit="text", original="Insoluble residue, percent by mass, Min: 0.6 x", formula=f"0.6 × x, where x = "
          f"declared percentage of {what}", tm=TM_CHEM, clause="6", table="Table 1", **chem)
    for key, metric, label, v, orig in [
        ("magnesia_max", "magnesia", "Magnesia (MgO)", 6.0, "Magnesia, percent by mass, Max 6.0"),
        ("sulphate_max", "sulphuric_anhydride", "Sulphate (SO3)", 3.5,
         "Total sulphur content calculated as sulphuric anhydride (SO3), percent by mass, Max 3.5"),
        ("loss_on_ignition_max", "loss_on_ignition", "Loss on ignition", 5.0, "Loss on ignition, percent by mass, Max 5.0"),
    ]:
        s.add(key, group="chemical", metric=metric, label=label, limit="max", value=v, unit="%", original=orig,
              tm=TM_CHEM, clause="6", table="Table 1", **chem)
    alk = None
    if part == 1:
        alk = req(s.std, f"req:{f}:-general:alkali_recommended_max_high_flyash", group="chemical", metric="alkali",
                  label="Alkali content (recommended)", limit="max", value=0.9, unit="%",
                  original="in the case of cement having a minimum fly ash content of 30 percent, a maximum alkali "
                           "content of 0.9 percent, expressed as sodium oxide (Na2O+ 0.658 K2O) is recommended",
                  condition="Cement with at least 30% fly ash, when the aggregates are alkali-reactive "
                            "(recommendation)", formula=ALKALI_FORMULA, amended_by=f"amd:{f}:A1", tm=TM_CHEM,
                  source=s.src, page=page_of(s.src, "minimum fly ash content of 30"), clause="6 Note")
    marking_extra = "; percentage of fly ash added" if part == 1 else "; percentage of each pozzolana added"
    common_rows(s, cl=STD_COMMON_CL | {"marking_extra": marking_extra}, annex="B", chem_table=chem["find"],
                phys_table="Table 2 Physical Requirements for Portland Pozzolana Cement", fineness=300,
                drying_shrinkage=True, alkali_extra=alk)
    if part == 1:
        std = standard_row(f, is_number="IS 1489", part="1", year=2015,
                           title="Portland pozzolana cement — Specification: Part 1 Fly ash based",
                           plain="PPC (Portland pozzolana cement), fly ash based",
                           summary="The Indian Standard for fly-ash-based Portland pozzolana cement (PPC), with "
                                   "15–35% fly ash. It sets the fly ash share, chemistry, fineness (300 m²/kg), "
                                   "soundness, setting times, strengths (16/22/33 MPa) and drying shrinkage, plus "
                                   "bagging, marking and testing rules.")
        amd = amendments_rows(f, [(1, "2018-07", "Recommends at most 0.9% alkali for cement with at least 30% fly "
                                   "ash (reactive aggregates). Bound into the same PDF.", s.src)])
    else:
        std = standard_row(f, is_number="IS 1489", part="2", year=2015,
                           title="Portland pozzolana cement — Specification: Part 2 Calcined clay based",
                           plain="PPC (Portland pozzolana cement), calcined clay based",
                           summary="The Indian Standard for calcined-clay-based Portland pozzolana cement, with "
                                   "10–25% calcined clay (or clay plus fly ash). Same physical limits as fly-ash PPC.")
        amd = []
    write_folder(f, {"standards": [std], "requirements": s.rows, "amendments": amd},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 8042:2015 white cement
def is_8042():
    f = "IS-8042-2015"
    s = Std(f)
    a1 = f"amd:{f}:A1"
    manufacture_additives(s, "4.1", "not more than a total of 1.0 percent")
    s.add("performance_improver_total_max", group="composition", metric="performance_improver_total",
          label="Limestone, dolomite and marble added as performance improvers", limit="max", value=10, unit="%",
          original="the total limit of their addition shall not be more than 10 percent", amended_by=a1,
          history="Before A1 (2023): 8 percent.", source=f"src:{f}-A1", page=1, clause="4.1.1")
    s.add("performance_improver_cao_mgo_min", group="composition", metric="improver_cao_mgo",
          label="CaO + MgO in the performance improver", limit="min", value=50, unit="%",
          original="CaO + MgO shall not be less than 50 percent by mass of performance improver", clause="4.1.1",
          find="CaO + MgO shall not be less than 50")
    s.add("performance_improver_whiteness_min", group="composition", metric="improver_whiteness",
          label="Whiteness of the performance improver", limit="min", value=70, unit="%",
          original="Whiteness shall not be less than 70 percent when tested as per Annex B", clause="4.1.1",
          find="Whiteness shall not be less than 70")
    chem = dict(find="Table 1 Chemical Requirements for White Portland Cement")
    s.add("lime_saturation_factor", group="chemical", metric="lime_saturation_factor", label="Lime saturation factor",
          limit="range", value=0.66, value_max=1.02, unit="ratio",
          original="Ratio of percentage of lime to percentages of silica, alumina and iron oxide: 0.66 – 1.02",
          formula=LSF_FORMULA, tm=TM_CHEM, clause="5", table="Table 1", **chem)
    for key, metric, label, v, orig in [
        ("iron_oxide_max", "iron_oxide", "Iron oxide (Fe2O3)", 1.0, "Iron oxide, percent by mass, Max 1.0"),
        ("insoluble_residue_max", "insoluble_residue", "Insoluble residue", 4.0, "Insoluble residue, percent by mass, Max 4.0"),
        ("magnesia_max", "magnesia", "Magnesia (MgO)", 6.0, "Magnesia, percent by mass, Max 6.0"),
        ("sulphate_max", "sulphuric_anhydride", "Sulphate (SO3)", 3.5,
         "Total sulphur content calculated as sulphuric anhydride (SO3), percent by mass, Max 3.5"),
        ("loss_on_ignition_max", "loss_on_ignition", "Loss on ignition", 7.0, "Loss on ignition, percent by mass, Max 7.0"),
    ]:
        s.add(key, group="chemical", metric=metric, label=label, limit="max", value=v, unit="%", original=orig,
              tm=TM_CHEM, clause="5", table="Table 1", **chem)
    phys = "Table 2 Physical Requirements for White Portland Cement"
    s.add("whiteness_min", group="physical", metric="whiteness", label="Degree of whiteness (reflectance)",
          limit="min", value=70, unit="%",
          original="Degree of whiteness in terms of reflectance of neat cement ring, percent, Min 70",
          clause="6", table="Table 2", find=phys)
    common_rows(s, cl=dict(chem="5", phys="6", bag="9.1.1", marking="10.1", sampling="11.1.1", indep="12.2.2",
                           rejection="13.2", marking_extra="; type and percentage of performance improvers added"),
                annex="C", chem_table=chem["find"], phys_table=phys, has_prestressed=False,
                fineness_note="Buyers may additionally agree a dry-sieving fineness (IS 4031 Part 1).")
    # IS 8042 has no alkali note in Table 1; drop the generic alkali row added by common_rows.
    s.rows = [r for r in s.rows if not r["id"].endswith(":alkali_recommended_max")]
    std = standard_row(f, is_number="IS 8042", part="", year=2015, title="White Portland cement — Specification",
                       plain="White cement",
                       summary="The Indian Standard for white Portland cement, used for decorative work, tiles and "
                               "putty. It limits iron oxide (1.0%) to keep the colour white, requires at least 70% "
                               "whiteness, and has the same strength and setting limits as basic cement "
                               "(16/22/33 MPa). Amendment 1 (2023) raised the limestone/dolomite/marble additive "
                               "limit to 10%.")
    amd = amendments_rows(f, [(1, "2023-05", "Raises the performance-improver limit from 8% to 10%; drops jute bags "
                                             "and adds PP block-bottom valve sacks.", f"src:{f}-A1")])
    write_folder(f, {"standards": [std], "requirements": s.rows, "amendments": amd},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 12330:1988 SRC
def is_12330():
    f = "IS-12330-1988"
    s = Std(f)
    vis = "Checked on the page image (scan)."
    chem = dict(find="CHEMICAL .ZQUlRBM8NT8I'OR SULPHATB")  # OCR'd table title, as extracted
    s.add("lime_saturation_factor", group="chemical", metric="lime_saturation_factor", label="Lime saturation factor",
          limit="range", value=0.66, value_max=1.02, unit="ratio",
          original="Not greater than 1.02 and not less than 0.66", formula=LSF_FORMULA, tm=TM_CHEM, clause="4.1",
          table="Table 1", note=vis, **chem)
    for key, metric, label, v, orig, extra in [
        ("insoluble_residue_max", "insoluble_residue", "Insoluble residue", 4, "Not more than 4", {}),
        ("magnesia_max", "magnesia", "Magnesia (MgO)", 6, "Not more than 6", {}),
        ("sulphate_max", "sulphuric_anhydride", "Sulphate (SO3)", 2.5, "Not more than 2.5", {}),
        ("c3a_max", "tricalcium_aluminate", "Tricalcium aluminate (C3A)", 5, "Not more than 5",
         {"formula": "C3A = 2.65 Al2O3 − 1.69 Fe2O3"}),
        ("c4af_2c3a_max", "c4af_plus_2c3a", "C4AF + 2 × C3A", 25, "Not more than 25",
         {"formula": "C4AF = 3.043 Fe2O3; C3A = 2.65 Al2O3 − 1.69 Fe2O3"}),
        ("loss_on_ignition_max", "loss_on_ignition", "Loss on ignition", 5, "Not more than 5", {}),
    ]:
        s.add(key, group="chemical", metric=metric, label=label, limit="max", value=v, unit="%", original=orig,
              tm=TM_CHEM, clause="4.1", table="Table 1", note=vis, **extra, **chem)
    s.add("fineness_min", group="physical", metric="fineness", label="Fineness (Blaine specific surface)",
          limit="min", value=225, unit="m²/kg",
          original="the specific surface of cement shall be not less than 225 m2/kg", tm=TM_FINENESS, clause="5.1",
          find="specific surface of cement shall be not less than")
    snd = dict(find="5.2 Soundae")
    s.add("soundness_le_chatelier_max", group="physical", metric="soundness_le_chatelier",
          label="Soundness, Le-Chatelier expansion", limit="max", value=10, unit="mm",
          original="unaerated sulphate resisting Portland cement shall not have an expansion of more than 10 mm and "
                   "0.8 percent, respectively", tm=TM_LECH, clause="5.2.1", **snd)
    s.add("soundness_autoclave_max", group="physical", metric="soundness_autoclave",
          label="Soundness, autoclave expansion", limit="max", value=0.8, unit="%",
          original="... 10 mm and 0.8 percent, respectively", tm=TM_AUTO, clause="5.2.1", **snd)
    aerated(s, "5.2.1.1", snd)
    st = dict(find="Initial setting time in minutes")
    s.add("setting_initial_min", group="physical", metric="setting_time_initial", label="Initial setting time",
          limit="min", value=30, unit="min", original="Initial setting time in minutes, not less than 30", tm=TM_SET,
          clause="5.3", **st)
    s.add("setting_final_max", group="physical", metric="setting_time_final", label="Final setting time",
          limit="max", value=600, unit="min", original="Final setting time in minutes, not more than 600", tm=TM_SET,
          clause="5.3", **st)
    s.add("false_set_ratio_min", group="physical", metric="false_set_ratio", label="False-set penetration ratio",
          limit="min", value=50, unit="%", original="expressed as percent, shall not be less than 50",
          condition="Only if the cement shows false set", tm=TM_SET, clause="5.3.1", **st)
    s.add("sulphate_expansion_max", group="physical", metric="sulphate_expansion",
          label="Sulphate expansion at 14 days", limit="max", value=0.045, unit="%",
          original="shall not be more than 0.045 percent at 14 days",
          condition="Optional test, only if agreed when ordering", clause="5.4.1", find="5.4 Salphate Espaa",
          note="OCR reads 'o045 percent at 11 days'; the page image shows 0.045 percent at 14 days. The compendium "
               "prints 0.45 percent, which is a misprint.", review="flagged")
    for (age, words, days), v in zip(AGES, [10, 16, 33], strict=True):
        s.add(f"compressive_strength_{age}h_min", group="physical", metric="compressive_strength",
              label=f"Compressive strength at {days}", limit="min", value=v, unit="MPa",
              original=f"{words}, not less than {v} MPa", age=age, tm=TM_COMP, clause="5.5",
              find="5.5 COlDpre")
    s.add("strength_progressive", group="physical", metric="strength_progression",
          label="Strength must keep increasing", limit="text",
          original="sulphate resisting Portland cement shall show a progressive increase in strength from the "
                   "strength at 72 h", tm=TM_COMP, clause="5.7", find="5.7 Notwithstanding")
    manufacture_additives(s, "3.1", "not more than one percent of")
    s.rows[-1]["original_text"] = "not more than one percent of air-entraining agents or other agents"
    s.rows[-1]["value"] = "1"
    s.add("bag_net_mass", group="packing", metric="bag_net_mass", label="Average net cement per bag", limit="exact",
          value=50, unit="kg", original="The average net mass of cement per bag shall be 50 kg", clause="8.2",
          find="average net mass of cement per bag shall be 50")
    s.add("bag_shortfall_share_max", group="packing", metric="bags_short_over_2pct",
          label="Share of sampled bags more than 2% under weight", limit="max", value=5, unit="%",
          original="The number of bags in a sample showing a minus error greater than 2 percent of the specified net "
                   "mass (50 kg) shall be not more than 5 percent", clause="A-1.1", find="minus error greater than 2")
    s.add("bag_shortfall_max", group="packing", metric="bag_shortfall", label="Largest allowed shortfall in any bag",
          limit="max", value=4, unit="%", original="the minus error in none of such bags in the sample shall exceed "
          "4 percent of the specified net mass", condition="4% of 50 kg = 2 kg", clause="A-1.1",
          find="minus error greater than 2")
    s.add("truck_load_tolerance", group="packing", metric="load_tolerance", label="Tolerance on a truck/wagon load",
          limit="range", value=0, value_max=0.5, unit="%",
          original="In case of a wagon/truck load of 20 to 25 tonnes, the overall tolerance on net mass of cement "
                   "shall be zero to +0.5 percent", condition="Wagon or truck loads of 20–25 t", clause="A-1.2",
          find="wagon/truck load of 20 to 25")
    s.add("marking_content", group="marking", metric="marking_content", label="What the bag must show",
          limit="text", original="Manufacturer's name or registered trade-mark; the words 'sulphate resisting "
                                 "Portland cement'; the number of bags (net mass) to the tonne or the average net mass",
          note="This 1988 standard has no best-before date requirement.", clause="8.1",
          find="sulphate resisting Portland cement' and the number of bags")
    s.add("sampling_window", group="sampling", metric="sampling_window", label="Take samples within", limit="max",
          value=3, unit="weeks", original="The samples shall be taken within three weeks of the delivery",
          clause="9.1.1", find="taken within three weeks")
    s.add("test_start_window", group="sampling", metric="test_start_window", label="Start tests within", limit="max",
          value=1, unit="week", original="all the tests shall be commenced within one week of sampling",
          clause="9.1.1", find="taken within three weeks")
    s.add("retest_after_storage_bulk", group="sampling", metric="retest_after_storage",
          label="May be retested if stored longer than", limit="max", value=6, unit="months",
          original="Cement remaining in bulk storage at the mill, prior to shipment, for more than six months ... "
                   "may be retested before use", condition="Bulk cement at the mill", clause="11.2",
          find="bulk storage at the")
    s.add("retest_after_storage_bags", group="sampling", metric="retest_after_storage",
          label="May be retested if stored longer than", limit="max", value=3, unit="months",
          original="cement in bags in local storage in the hands of a vendor for more than 3 months after completion "
                   "of tests, may be retested before use", condition="Bagged cement with a dealer", clause="11.2",
          find="bulk storage at the")
    std = standard_row(f, is_number="IS 12330", part="", year=1988,
                       title="Specification for sulphate resisting Portland cement",
                       plain="SRC (sulphate resisting cement)",
                       summary="The Indian Standard for sulphate resisting Portland cement (SRC), for foundations and "
                               "concrete in contact with sulphate-rich soil or ground water and sea water. It caps "
                               "tricalcium aluminate at 5% and sets chemistry, fineness, soundness, setting times "
                               "and 3-, 7- and 28-day strengths (10/16/33 MPa). Reaffirmed 2009; no amendments "
                               "in our copy.")
    write_folder(f, {"standards": [std], "requirements": s.rows},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 16415:2015 composite cement
def is_16415():
    f = "IS-16415-2015"
    s = Std(f)
    a1 = f"amd:{f}:A1"
    sa1 = f"src:{f}-A1"
    for key, label, lim, v, vmax, orig, cond, hist in [
        ("clinker_content_min", "Portland cement clinker", "min", 45, None, "Portland cement clinker 45, Min",
         "When made from clinker", "Before A1 (2023): clinker/OPC 35–65%."),
        ("opc_content_min", "Ordinary Portland cement", "min", 50, None, "Ordinary Portland cement 50, Min",
         "When blended from OPC", "Before A1 (2023): clinker/OPC 35–65%."),
        ("fly_ash_content", "Fly ash", "range", 10, 25, "Fly ash 10 - 25", "", "Before A1 (2023): 15–35%."),
        ("slag_content", "Granulated slag", "range", 25, 40, "Granulated slag 25 - 40", "", "Before A1 (2023): 20–50%."),
    ]:
        s.add(key, group="composition", metric=key.removesuffix("_min"), label=f"{label} in the cement", limit=lim,
              value=v, value_max=vmax, unit="%", original=orig, condition=cond, amended_by=a1, history=hist,
              source=sa1, page=1, clause="5.1", table="Table 1")
    homogeneity(s, "5.1", "slag and fly ash")
    manufacture_additives(s, "5.1", "not more than a total of 1.0 percent")
    chem = dict(find="Table 2 Chemical Requirements for Composite Cement")
    s.add("insoluble_residue_max", group="chemical", metric="insoluble_residue", label="Insoluble residue",
          limit="text", original="Insoluble residue, percent by mass, Max: x + 4.0(100 − x)/100",
          formula=IR_FORMULA.format(what="pozzolana"), tm=TM_CHEM, clause="6", table="Table 2", **chem)
    s.add("insoluble_residue_min", group="chemical", metric="insoluble_residue", label="Insoluble residue",
          limit="text", original="Insoluble residue, percent by mass, Min: 0.6 x",
          formula="0.6 × x, where x = declared percentage of pozzolana", tm=TM_CHEM, clause="6", table="Table 2",
          **chem)
    for key, metric, label, v, orig in [
        ("magnesia_max", "magnesia", "Magnesia (MgO)", 8.0, "Magnesia, percent by mass, Max 8.0"),
        ("sulphate_max", "sulphuric_anhydride", "Sulphate (SO3)", 3.5,
         "Total sulphur content calculated as sulphuric anhydride (SO3), percent by mass, Max 3.5"),
        ("sulphide_sulphur_max", "sulphide_sulphur", "Sulphide sulphur (S)", 0.75, "Sulphide sulphur (S), Max 0.75"),
        ("loss_on_ignition_max", "loss_on_ignition", "Loss on ignition", 5.0, "Loss on ignition, percent by mass, Max 5.0"),
    ]:
        s.add(key, group="chemical", metric=metric, label=label, limit="max", value=v, unit="%", original=orig,
              tm=TM_CHEM, clause="6", table="Table 2", **chem)
    common_rows(s, cl=STD_COMMON_CL | {"marking_extra": "; percentage of fly ash and slag added"}, annex="B",
                chem_table=chem["find"], phys_table="Table 3 Physical Requirements for Composite Cement",
                fineness=300, drying_shrinkage=True, strength=(23, 33, 43), strength_amd=(a1, sa1, (16, 22, 33)))
    std = standard_row(f, is_number="IS 16415", part="", year=2015, title="Composite cement — Specification",
                       plain="Composite cement (clinker + fly ash + slag)",
                       summary="The Indian Standard for composite cement, made from clinker or OPC with both fly ash "
                               "and granulated slag. Since Amendment 1 (2023): at least 45% clinker (or 50% OPC), "
                               "10–25% fly ash and 25–40% slag, and strengths of 23/33/43 MPa at 3/7/28 days.")
    amd = amendments_rows(f, [(1, "2023-02", "Changes proportions (clinker ≥45% or OPC ≥50%, fly ash 10–25%, slag "
                                             "25–40%) and raises strengths to 23/33/43 MPa.", sa1)])
    write_folder(f, {"standards": [std], "requirements": s.rows, "amendments": amd},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 18189:2023 calcined clay limestone
def is_18189():
    f = "IS-18189-2023"
    s = Std(f)
    t1 = dict(find="Table 1 Material Proportions")
    for key, label, v, vmax, orig, cond in [
        ("clinker_content", "Portland cement clinker", 50, 80, "50 to 80 (in case clinker is used)", "When made from clinker"),
        ("opc_content", "Ordinary Portland cement", 55, 85, "55 to 85 (in case OPC is used)", "When blended from OPC"),
        ("calcined_clay_content", "Calcined clay", 10, 35, "Calcined clay 10 to 35", ""),
        ("limestone_content", "Limestone", 5, 20, "Limestone 5 to 20", ""),
    ]:
        s.add(key, group="composition", metric=key, label=f"{label} in the cement", limit="range", value=v,
              value_max=vmax, unit="%", original=orig, condition=cond, clause="5.1", table="Table 1", **t1)
    s.add("clay_kaolinite_min", group="composition", metric="kaolinite", label="Kaolinite in the raw clay",
          limit="min", value=40, unit="%", original="The raw clay ... shall contain a minimum of 40 percent kaolinite",
          clause="4.1", find="minimum of 40 percent kaolinite")
    s.add("limestone_carbonate_min", group="composition", metric="limestone_carbonates",
          label="Calcium + magnesium carbonates in the limestone", limit="min", value=75, unit="%",
          original="The limestone ... shall contain at least 75 percent of calcium and magnesium carbonates",
          clause="4.2", find="at least 75 percent of calcium and magnesium carbonates")
    s.add("limestone_cao_mgo_min", group="composition", metric="limestone_cao_mgo",
          label="CaO + MgO in the limestone", limit="min", value=44, unit="%",
          original="The total of calcium oxide and magnesium oxide content in the limestone shall not be less than "
                   "44 percent", clause="4.2", find="shall not be less than 44 percent")
    s.add("blend_clay_fineness_min", group="composition", metric="clay_fineness",
          label="Fineness of the calcined clay (or clay + limestone)", limit="min", value=600, unit="m²/kg",
          original="the fineness of the calcined clay, or the blend of calcined clay and fine ground limestone ... "
                   "shall not be less than 600 m2/kg", condition="Only when the cement is made by blending",
          tm=TM_FINENESS, clause="5.2", find="shall not be less than 600 m2/kg")
    s.add("blend_clinker_fineness", group="composition", metric="clinker_fineness", label="Fineness of the clinker",
          limit="range", value=225, value_max=250, unit="m²/kg",
          original="the fineness of the clinker shall be between 225 m2/kg and 250 m2/kg",
          condition="Only when the cement is made by blending", tm=TM_FINENESS, clause="4.3",
          find="between 225 m2/kg and 250 m2/kg")
    manufacture_additives(s, "5.2", "not more than a total of 1.0 percent")
    chem = dict(find="Table 2 Chemical Requirements for Portland Calcined Clay Limestone Cement")
    s.add("insoluble_residue_max", group="chemical", metric="insoluble_residue", label="Insoluble residue",
          limit="text", original="Insoluble residue, percent by mass, Max: x + 4.0 × (100 − x)/100",
          formula=IR_FORMULA.format(what="calcined clay"), tm=TM_CHEM, clause="6", table="Table 2", **chem)
    s.add("insoluble_residue_min", group="chemical", metric="insoluble_residue", label="Insoluble residue",
          limit="text", original="Insoluble residue, percent by mass, Min: 0.40 × x",
          formula="0.40 × x, where x = declared percentage of calcined clay", tm=TM_CHEM, clause="6", table="Table 2",
          **chem)
    for key, metric, label, v, orig in [
        ("magnesia_max", "magnesia", "Magnesia (MgO)", 6.0, "Magnesia, percent by mass, Max 6.0"),
        ("sulphate_max", "sulphuric_anhydride", "Sulphate (SO3)", 3.5,
         "Total sulphur content calculated as sulphuric anhydrite (SO3), percent by mass, Max 3.5"),
        ("loss_on_ignition_max", "loss_on_ignition", "Loss on ignition", 10.0,
         "Loss on ignition (as per IS 4032), percent by mass Max: 10.0"),
    ]:
        s.add(key, group="chemical", metric=metric, label=label, limit="max", value=v, unit="%", original=orig,
              tm=TM_CHEM, clause="6", table="Table 2", **chem)
    cl = dict(STD_COMMON_CL, bag="10.1.1", marking_extra="")
    common_rows(s, cl=cl, annex="D", chem_table=chem["find"],
                phys_table="Table 3 Physical Requirements for Portland Calcined Clay Limestone Cement", fineness=400,
                drying_shrinkage=True, strength=(23, 33, 43), alkali=0.75)
    std = standard_row(f, is_number="IS 18189", part="", year=2023,
                       title="Portland calcined clay limestone cement — Specification",
                       plain="Portland calcined clay limestone cement (often called LC3)",
                       summary="The Indian Standard (2023) for a low-carbon cement made from clinker or OPC with "
                               "10–35% calcined clay and 5–20% limestone. Fineness at least 400 m²/kg and strengths "
                               "of 23/33/43 MPa at 3/7/28 days, plus raw-material rules for the clay and limestone.")
    write_folder(f, {"standards": [std], "requirements": s.rows},
                 check={"compare": {"source": COMP, "pages": COMP_PAGES[f]}})


# =========================================================================== IS 4031 test methods (D-54)
def tm_row(tid, std, title, summary, src, find, clause):
    return {"id": tid, "standard_id": std, "title": title, "plain_summary": summary, "source_id": src,
            "page": str(page_of(src, find)), "clause": clause}


def lab_rh(s, src_amd, amd):
    s.add("lab_humidity_min", group="test_condition", metric="lab_humidity", label="Laboratory relative humidity",
          limit="min", value=65, unit="%", original="Substitute 'not less than 65 percent' for '65 ± 5 percent'",
          amended_by=amd, history="Before A2 (2013): 65 ± 5 percent.", source=src_amd, page=1, clause="3.1")


def lab_temp(s, tm, clause="3.1", find="27", page=None, note=""):
    s.add("lab_temperature", group="test_condition", metric="lab_temperature",
          label="Temperature of room, materials and water", limit="exact", value=27, unit="°C",
          original="shall be maintained at 27 ± 2°C", condition="Tolerance ± 2 °C", tm=tm, clause=clause,
          find=find, page=page, note=note)


def is_4031():
    # Part 3 soundness
    f = "IS-4031-3-1988"
    s = Std(f)
    tms = [
        tm_row(TM_LECH, s.std, "Le-Chatelier soundness test",
               "Cement paste is set in a small split brass ring with two pointers, kept in water for 24 hours, then "
               "boiled for 3 hours. How far the pointers spread (in mm) shows whether the cement expands after "
               "setting, which would crack concrete.", s.src, "5. LE-CHATELIER METHOD", "5"),
        tm_row(TM_AUTO, s.std, "Autoclave soundness test",
               "A 25 × 25 mm bar of cement paste is cured for 24 hours, then heated in high-pressure steam "
               "(2.1 MPa, about 216 °C) for 3 hours. Its length change (as a percentage) shows expansion from "
               "free lime and magnesia.", s.src, "6. AUTOCLAVE METHOD", "6"),
    ]
    s.add("lech_water_factor", group="test_condition", metric="water_factor",
          label="Water used, as a share of standard-consistency water", limit="exact", value=0.78, unit="ratio",
          original="cement paste formed by gauging cement with 0.78 times the water required to give a paste of "
                   "standard consistency", tm=TM_LECH, clause="5.2.1", find="0'78 times")
    s.add("lech_boil_time", group="test_condition", metric="boil_time", label="Boiling time", limit="exact", value=3,
          unit="h", original="keep it boiling for three hours", tm=TM_LECH, clause="5.2.2",
          find="keep it boiling")
    s.add("lech_heat_up_time", group="test_condition", metric="heat_up_time", label="Time to bring water to boil",
          limit="range", value=25, value_max=30, unit="min", original="Bring the water to boiling ... in 25 to 30 "
          "minutes", tm=TM_LECH, clause="5.2.2", find="in 25 to 30 minutes")
    s.add("aeration_days", group="test_condition", metric="aeration_time", label="Aeration before a retest",
          limit="exact", value=7, unit="days", original="spread out the cement in a layer of 75 mm thickness and "
          "store it for 7 days ... relative humidity of 50 to 80 percent", tm=TM_LECH, clause="5.4",
          find="layer of 75 mm thickness")
    s.add("autoclave_pressure", group="test_condition", metric="autoclave_pressure", label="Autoclave steam pressure",
          limit="exact", value=2.1, unit="MPa", original="The 2.1 ± 0.1 MPa pressure shall be "
          "maintained for 3 h", condition="Tolerance ± 0.1 MPa (about 216 °C)", tm=TM_AUTO, clause="6.3.2", find="maintained for")
    s.add("autoclave_hold_time", group="test_condition", metric="autoclave_time", label="Time held at pressure",
          limit="exact", value=3, unit="h", original="The 2.1 ± 0.1 MPa pressure shall be maintained for 3 h",
          tm=TM_AUTO, clause="6.3.2", find="maintained for")
    lab_temp(s, TM_LECH, page=2, note="OCR garbles '27 ± 2°C' on this page ('ZT ... :I: 2°C').")
    lab_rh(s, f"src:{f}-A2", f"amd:{f}:A2")
    std = standard_row(f, is_number="IS 4031", part="3", year=1988,
                       title="Methods of physical tests for hydraulic cement: Part 3 Determination of soundness",
                       plain="Cement soundness test (expansion)", kind="test_method",
                       summary="How labs check that set cement will not expand and crack: the Le-Chatelier ring test "
                               "and the autoclave bar test. Cement standards set the pass limits.")
    amd = amendments_rows(f, [(1, "1993-03", "Water bath must have means of heating.", f"src:{f}-A1"),
                              (2, "2013-06", "Lab humidity: not less than 65% (was 65 ± 5%).", f"src:{f}-A2")])
    write_folder(f, {"standards": [std], "test_methods": tms, "requirements": s.rows, "amendments": amd})

    # Part 4 consistency
    f = "IS-4031-4-1988"
    s = Std(f)
    tms = [tm_row(TM_CONSIST, s.std, "Standard consistency of cement paste",
                  "Trial pastes with different amounts of water are tested in a Vicat apparatus until the plunger "
                  "stops 5–7 mm from the bottom of the mould. That water percentage (P) is then used to mix pastes "
                  "and mortars for the other tests.", s.src, "5. PROCEDURE", "5")]
    s.add("plunger_stop", group="test_condition", metric="plunger_penetration_stop",
          label="Plunger stops this far from the bottom", limit="range", value=5, value_max=7, unit="mm",
          original="penetrate to a point 5 to 7 mm from the bottom of the Vicat mould", tm=TM_CONSIST, clause="5.1",
          find="5 to 7 mm from the")
    s.add("gauging_time", group="test_condition", metric="gauging_time", label="Mixing (gauging) time",
          limit="range", value=3, value_max=5, unit="min", original="the time of gauging is not less than 3 minutes, "
          "nor more than 5 min", tm=TM_CONSIST, clause="5.2", find="not less than 3 minutes")
    lab_temp(s, TM_CONSIST, find="27 ± 2")
    lab_rh(s, f"src:{f}-A2", f"amd:{f}:A2")
    std = standard_row(f, is_number="IS 4031", part="4", year=1988,
                       title="Methods of physical tests for hydraulic cement: Part 4 Determination of consistency "
                             "of standard cement paste", plain="Cement standard consistency test",
                       kind="test_method",
                       summary="How labs find the water needed for a standard cement paste (P), which the setting "
                               "time, soundness and strength tests then use.")
    amd = amendments_rows(f, [(2, "2013-06", "Lab humidity: not less than 65% (was 65 ± 5%). Amendment 1 is "
                                             "already incorporated in the reprint.", f"src:{f}-A2")])
    write_folder(f, {"standards": [std], "test_methods": tms, "requirements": s.rows, "amendments": amd})

    # Part 5 setting time
    f = "IS-4031-5-1988"
    s = Std(f)
    tms = [tm_row(TM_SET, s.std, "Initial and final setting time",
                  "A cement paste block is tested with the Vicat needle. Initial set is when the needle can no longer "
                  "pierce to within 5 mm of the bottom; final set is when the needle marks the surface but the "
                  "ring attachment does not. Times are counted from adding water and reported to the nearest "
                  "5 minutes.", s.src, "5. PROCEDURE", "5")]
    s.add("water_factor", group="test_condition", metric="water_factor",
          label="Water used, as a share of standard-consistency water", limit="exact", value=0.85, unit="ratio",
          original="gauging the cement with 0.85 times the water required to give a paste of standard consistency",
          tm=TM_SET, clause="5.1", find="0.85 times")
    s.add("initial_set_penetration", group="test_condition", metric="initial_set_point",
          label="Initial set: needle stops this far from the bottom", limit="exact", value=5.0,
          unit="mm", condition="Tolerance ± 0.5 mm", original="fails to pierce the block beyond 5.0 ± 0.5 mm measured from the bottom of the mould",
          tm=TM_SET, clause="5.2", find="5.0 ± 0.5 mm")
    s.add("report_rounding", group="test_condition", metric="report_rounding", label="Results reported to the nearest",
          limit="exact", value=5, unit="min", original="reported to the nearest five minutes", tm=TM_SET,
          clause="6.1", find="nearest five minutes")
    lab_temp(s, TM_SET, find="27 ± 2")
    lab_rh(s, f"src:{f}-A2", f"amd:{f}:A2")
    std = standard_row(f, is_number="IS 4031", part="5", year=1988,
                       title="Methods of physical tests for hydraulic cement: Part 5 Determination of initial and "
                             "final setting times", plain="Cement setting time test", kind="test_method",
                       summary="How labs measure when cement paste starts to stiffen (initial set) and when it has "
                               "hardened (final set), using the Vicat needle.")
    amd = amendments_rows(f, [(1, "1993-03", "Gauging trowel per IS 10086.", f"src:{f}-A1"),
                              (2, "2013-06", "Lab humidity: not less than 65% (was 65 ± 5%).", f"src:{f}-A2")])
    write_folder(f, {"standards": [std], "test_methods": tms, "requirements": s.rows, "amendments": amd})

    # Part 6 compressive strength
    f = "IS-4031-6-1988"
    s = Std(f)
    tms = [tm_row(TM_COMP, s.std, "Compressive strength of cement mortar cubes",
                  "Mortar of 1 part cement to 3 parts standard sand is vibrated into 70.6 mm cubes, cured moist for "
                  "24 hours and then under water at 27 °C. Three cubes are crushed at each age (e.g. 3, 7 and "
                  "28 days); strength = maximum load ÷ area.", s.src, "6. PREPARATION OF TEST SPECIMENS", "6–8")]
    for key, label, v, unit, orig in [
        ("cement_mass", "Cement per cube", 200, "g", "Cement 200 g"),
        ("sand_mass", "Standard sand per cube", 600, "g", "Standard Sand 600 g"),
    ]:
        s.add(key, group="test_condition", metric=key, label=label, limit="exact", value=v, unit=unit, original=orig,
              tm=TM_COMP, clause="6.1.2", find="Cement 200")
    s.add("water_formula", group="test_condition", metric="mix_water", label="Mixing water", limit="text",
          original="Water (P/4 + 3.0) percent of combined mass of cement and sand, where P is the percentage of "
                   "water required to produce a paste of standard consistency", formula="P/4 + 3.0 (% of cement + "
                   "sand)", tm=TM_COMP, clause="6.1.2", find="combined mass of")
    s.add("cube_size", group="test_condition", metric="cube_size", label="Cube size", limit="exact", value=70.6,
          unit="mm", original="The mould shall be of 70.6 mm size", tm=TM_COMP, clause="5.3", find="Cube Mould")
    s.add("vibration_time", group="test_condition", metric="vibration_time", label="Vibration time", limit="exact",
          value=2, unit="min", original="The period of vibration shall be two minutes at the specified speed of "
          "12 000 ± 400 vibration per minute", tm=TM_COMP, clause="6.2.4", find="period of vibration")
    s.add("moist_curing_time", group="test_condition", metric="moist_curing_time",
          label="Moist curing before demoulding", limit="exact", value=24, unit="h",
          condition="Tolerance ± 1 h",
          original="Keep the filled moulds in moist closet or moist room for 24 ± 1 hours",
          amended_by=f"amd:{f}:A2", history="Before A2 (2002): 24 hours.", tm=TM_COMP, clause="6.3", page=3,
          source=s.src)
    s.add("cubes_per_age", group="test_condition", metric="cubes_per_age", label="Cubes tested at each age",
          limit="exact", value=3, unit="count", original="Test three cubes for compressive strength for each period "
          "of curing", tm=TM_COMP, clause="7.1", find="Test three cubes")
    s.add("loading_rate", group="test_condition", metric="loading_rate", label="Loading rate", limit="exact",
          value=35, unit="N/mm²/min", original="the load shall be steadily and uniformly applied, starting from zero "
          "at a rate of 35 N/mm2/min", tm=TM_COMP, clause="7.1.1", find="at a rate of 35")
    s.add("outlier_rule", group="test_condition", metric="outlier_limit", label="Discard cubes differing from the "
          "average by more than", limit="max", value=10, unit="%", original="do not consider specimens ... that "
          "give strengths differing by more than 10 percent from the average value", tm=TM_COMP, clause="8.1",
          find="differing by more than 10 percent")
    lab_temp(s, TM_COMP, find="27 ±")
    std = standard_row(f, is_number="IS 4031", part="6", year=1988,
                       title="Methods of physical tests for hydraulic cement: Part 6 Determination of compressive "
                             "strength of hydraulic cement other than masonry cement",
                       plain="Cement strength test (mortar cubes)", kind="test_method",
                       summary="How labs measure cement strength: crush standard 1:3 cement-sand mortar cubes at set "
                               "ages. The cement standards give the minimum MPa at 3, 7 and 28 days.")
    amd = amendments_rows(f, [(1, "1993-03", "Gauging trowel per IS 10086.", s.src),
                              (2, "2002-03", "Moist curing 24 ± 1 hours (was 24 hours).", s.src),
                              (3, "2003-02", "Editorial correction in 6.1.2.", s.src)])
    write_folder(f, {"standards": [std], "test_methods": tms, "requirements": s.rows, "amendments": amd})

    # Methods we reference but do not hold (light rows, D-54); summaries from the compendium introduction
    refs = [
        {"id": TM_FINENESS, "standard_id": "", "title": "Fineness by Blaine air permeability (IS 4031 Part 2)",
         "plain_summary": "Air is drawn through a packed bed of cement; how easily it flows gives the specific "
                          "surface (m²/kg). Finer cement reacts faster and gains strength sooner.",
         "source_id": COMP, "page": str(page_of(COMP, "Blaines Air Permeability Test")), "clause": "Introduction"},
        {"id": TM_CHEM, "standard_id": "", "title": "Chemical analysis of cement (IS 4032)",
         "plain_summary": "Laboratory chemical analysis of cement for oxides such as lime, silica, magnesia, "
                          "sulphate, chloride and loss on ignition.",
         "source_id": COMP, "page": str(page_of(COMP, "chemical properties of tested based on IS 4032")),
         "clause": "Introduction"},
        {"id": TM_TRANSVERSE, "standard_id": "", "title": "Transverse strength of plastic mortar (IS 4031 Part 8)",
         "plain_summary": "Optional bending test on mortar prisms; limits are agreed between buyer and maker.",
         "source_id": COMP, "page": str(page_of(COMP, "IS 4031 (Part 8):1988")), "clause": "Introduction"},
        {"id": TM_SHRINK, "standard_id": "", "title": "Drying shrinkage (IS 4031 Part 10)",
         "plain_summary": "Measures how much mortar bars shrink as they dry, as a percentage of length.",
         "source_id": COMP, "page": str(page_of(COMP, "IS 4031 (Part 10):1988")), "clause": "Introduction"},
    ]
    write_folder("cement-test-references", {"test_methods": refs})


if __name__ == "__main__":
    is_269()
    is_455()
    is_1489(1)
    is_1489(2)
    is_8042()
    is_12330()
    is_16415()
    is_18189()
    is_4031()
    print("wrote cement folders")
