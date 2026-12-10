"""Transcription of IS 2062 (Part 1):2025, IS 2062:2011 (superseded, light record) and IS 432 (Part 1):2026
(dataset step 5, D-42, D-46, D-49, D-57).

Grades are the steel designations (E 250, ...); the quality (A, BR, B0, C) goes in `condition`, since the
mechanical limits are the same for every quality of a designation. Table 1's merged cells were checked on the
rendered page (BR+B0 share values for E 235–E 275; A+BR for E 300–E 650). Run from the repo root:

    python3 -I data/transcribe/steel.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import page_of, req, write_folder  # noqa: E402

F = "IS-2062-1-2025"
STD, SRC = f"std:{F}", f"src:{F}"
TM_TENSILE, TM_BEND, TM_IMPACT, TM_CHEM = ("tm:IS-1608-1:tensile", "tm:IS-1599:bend", "tm:IS-1757-1:charpy",
                                           "tm:IS-228:chemical")
CE_FORMULA = "CE = C + Mn/6 + (Cr + Mo + V)/5 + (Ni + Cu)/15"

# Table 1 (PDF p.5): designation -> [(qualities, C, Mn, S, P, Si, CE, de-oxidation)]
CHEM = {
    "E235": [("A", .20, 1.40, .045, .045, .40, .40, "Semi-killed/killed"),
             ("BR B0", .20, 1.40, .045, .045, .40, .39, "Semi-killed/killed"),
             ("C", .17, 1.40, .040, .040, .40, .38, "Killed")],
    "E250": [("A", .23, 1.50, .045, .045, .40, .42, "Semi-killed/killed"),
             ("BR B0", .22, 1.50, .045, .045, .40, .41, "Semi-killed/killed"),
             ("C", .20, 1.50, .040, .040, .40, .39, "Killed")],
    "E275": [("A", .23, 1.50, .045, .045, .40, .43, "Semi-killed/killed"),
             ("BR B0", .22, 1.50, .045, .045, .40, .42, "Semi-killed/killed"),
             ("C", .20, 1.50, .040, .040, .40, .41, "Killed")],
    "E300": [("A BR", .22, 1.50, .045, .045, .45, .44, "Semi-killed/killed"),
             ("B0", .20, 1.50, .045, .045, .45, .44, "Semi-killed/killed"),
             ("C", .20, 1.50, .040, .040, .45, .44, "Killed")],
    "E350": [("A BR", .22, 1.60, .045, .045, .45, .47, "Semi-killed/killed"),
             ("B0", .20, 1.60, .045, .045, .45, .47, "Semi-killed/killed"),
             ("C", .20, 1.60, .040, .040, .45, .45, "Killed")],
    "E410": [("A BR", .22, 1.65, .045, .045, .45, .50, "Semi-killed/killed"),
             ("B0", .20, 1.65, .045, .045, .45, .50, "Semi-killed/killed"),
             ("C", .20, 1.65, .040, .040, .45, .50, "Killed")],
    "E450": [("A BR", .22, 1.70, .045, .045, .45, .52, "Semi-killed/killed")],
    "E500": [("A BR", .22, 1.70, .030, .030, .50, .53, "Semi-killed/killed")],
    "E550": [("A BR", .22, 1.70, .020, .025, .50, .54, "Semi-killed/killed")],
    "E600": [("A BR", .22, 1.70, .020, .025, .50, .54, "Semi-killed/killed")],
    "E650": [("A BR", .22, 1.70, .015, .025, .50, .55, "Semi-killed/killed")],
}
# Table 3 (PDF pp.9–10): TS min; YS min by thickness (<=16, 16–40, 40–100, >100); elongation (<=40, 40–63,
# 63–100, >100); bend diameter (<=25, 25–30) in multiples of t; impact {quality: (temp °C or 'RT', J)}
MECH = {
    "E235": (360, (235, 225, 215, 195), (26, 25, 24, 22), ("2", "3"), 27, 9),
    "E250": (410, (250, 240, 230, 210), (23, 22, 21, 21), ("2", "3"), 27, 9),
    "E275": (430, (275, 265, 255, 225), (23, 22, 21, 19), ("2", "3"), 27, 9),
    "E300": (440, (300, 290, 280, 250), (22, 20, 19, 19), ("2", None), 27, 9),
    "E350": (490, (350, 330, 320, 290), (22, 21, 20, 18), ("2", None), 27, 9),
    "E410": (540, (410, 390, 380, 350), (20, 19, 18, 18), ("2", None), 25, 10),
    "E450": (570, (450, 430, 420, 390), (17, 17, 17, 17), ("2.5", None), 20, 10),
    "E500": (580, (500, 480, 470, 450), (15, 15, 15, 15), ("3", None), 15, 10),
    "E550": (650, (550, 530, 520, None), (12, None, None, None), ("3", None), 15, 10),
    "E600": (700, (600, 580, 570, None), (12, None, None, None), ("3.5", None), 15, 10),
    "E650": (750, (650, 630, 620, None), (12, None, None, None), ("4", None), 15, 10),
}
YS_BANDS = [(None, 16, "≤ 16 mm"), (16, 40, "> 16 to 40 mm"), (40, 100, "> 40 to 100 mm"), (100, None, "> 100 mm")]
EL_BANDS = [(None, 40, "≤ 40 mm"), (40, 63, "> 40 to ≤ 63 mm"), (63, 100, "> 63 to ≤ 100 mm"), (100, None, "> 100 mm")]
BEND_BANDS = [(None, 25, "≤ 25 mm"), (25, 30, "> 25 to ≤ 30 mm")]
GRADE_TEXT = {
    "E235": "Lowest-strength structural steel (yield at least 235 MPa); added in 2025.",
    "E250": "The common mild structural steel for beams, angles, channels and plates (yield at least 250 MPa).",
    "E275": "Yield at least 275 MPa.", "E300": "Yield at least 300 MPa.",
    "E350": "High-tensile structural steel, yield at least 350 MPa; common for bridges and heavy structures.",
    "E410": "Yield at least 410 MPa.", "E450": "Yield at least 450 MPa.",
    "E500": "Yield at least 500 MPa; added in 2025.", "E550": "Yield at least 550 MPa.",
    "E600": "Yield at least 600 MPa.", "E650": "Highest grade, yield at least 650 MPa.",
}
QUALITY_TEXT = {"A": "A (no impact test)", "BR": "BR (impact test optional, at room temperature)",
                "B0": "B0 (impact test at 0 °C)", "C": "C (impact test at −20 °C, killed steel)"}


def code(g):
    return g.replace("E", "E ")


def quals(q):
    return " and ".join(f"quality {x}" for x in q.split())


def is_2062_1():
    rows = []
    t1 = page_of(SRC, "Table 1 Chemical Composition")
    notes = page_of(SRC, "Carbon equivalent (CE) would be calculated")
    t3a, t3b = page_of(SRC, "Table 3 Mechanical Properties"), page_of(SRC, "Table 3 (Concluded)")

    def add(key, grade=None, **kw):
        rows.append(req(STD, f"req:{F}:{grade or '-general'}:{key}", grade_id=f"grade:{F}:{grade}" if grade else "",
                        source=SRC, **kw))

    for g, groups in CHEM.items():
        for q, c, mn, s, p, si, ce, deox in groups:
            qk = q.replace(" ", "_")
            cond = f"{quals(q)}; {deox.lower()}"
            for metric, label, v, dp in [("carbon", "Carbon", c, 2), ("manganese", "Manganese", mn, 2),
                                         ("sulphur", "Sulphur", s, 3), ("phosphorus", "Phosphorus", p, 3),
                                         ("silicon", "Silicon", si, 2)]:
                extra = {}
                if g == "E350" and metric == "carbon" and q == "A BR":
                    extra = dict(note="Table 1 Note 4: up to 0.24% carbon is allowed for E 350 A/BR when the steel "
                                      "is not micro-alloyed.")
                add(f"{metric}_max_{qk}", g, group="chemical", metric=metric, label=label, limit="max", value=v,
                    unit="%", original=f"{code(g)} {q}: {label} {v:.{dp}f} (ladle analysis, max)", condition=cond,
                    tm=TM_CHEM, page=t1, clause="8.1", table="Table 1", **extra)
            add(f"carbon_equivalent_max_{qk}", g, group="chemical", metric="carbon_equivalent",
                label="Carbon equivalent (weldability)", limit="max", value=ce, unit="%",
                original=f"{code(g)} {q}: Carbon Equivalent (CE), Max {ce:.2f}", condition=cond, formula=CE_FORMULA,
                tm=TM_CHEM, page=t1, clause="8.1", table="Table 1",
                note="Copper-bearing steel (suffix Cu): CE limit +0.02 (Table 1 Note 7).")

    for g, (ts, ys, el, bend, impact_j, _) in MECH.items():
        page = t3a if g in ("E235", "E250", "E275", "E300", "E350") else t3b
        add("tensile_strength_min", g, group="mechanical", metric="tensile_strength", label="Tensile strength",
            limit="min", value=ts, unit="MPa", original=f"{code(g)}: Tensile Strength Rm, Min {ts} MPa",
            tm=TM_TENSILE, page=page, clause="10.3", table="Table 3",
            note="Above 100 mm a lower value may be agreed (Table 3 Note 1)." if g == "E235" else "")
        for (lo, hi, words), v in zip(YS_BANDS, ys, strict=True):
            if v is None:
                continue
            add(f"yield_stress_min_{words_key(words)}", g, group="mechanical", metric="yield_stress",
                label="Yield stress", limit="min", value=v, unit="MPa",
                original=f"{code(g)}: Yield Stress ReH, Min, thickness/diameter {words}: {v} MPa",
                condition=f"Thickness or diameter {words}", size_min=lo, size_max=hi, tm=TM_TENSILE, page=page,
                clause="10.3", table="Table 3")
        for (lo, hi, words), v in zip(EL_BANDS, el, strict=True):
            if v is None:
                continue
            add(f"elongation_min_{words_key(words)}", g, group="mechanical", metric="elongation",
                label="Elongation at break", limit="min", value=v, unit="%",
                original=f"{code(g)}: Percentage Elongation A, Min, thickness/diameter {words}: {v}",
                condition=f"Thickness or diameter {words}; lengthwise test piece (crosswise: 2% lower for E 235–"
                          "E 500 up to 100 mm)", size_min=lo, size_max=hi, tm=TM_TENSILE, page=page, clause="10.3",
                table="Table 3")
        for (lo, hi, words), v in zip(BEND_BANDS, bend, strict=True):
            if v is None:
                continue
            add(f"bend_diameter_max_{words_key(words)}", g, group="mechanical", metric="bend_internal_diameter",
                label="Bend test internal diameter (180°)", limit="max", value=float(v), unit="×t",
                original=f"{code(g)}: Internal Bend Diameter, Max, {words}: {v}t",
                condition=f"Thickness or diameter {words}; no bend test above this", size_min=lo, size_max=hi,
                tm=TM_BEND, page=page, clause="11.3.1", table="Table 3")
        qualities = ["BR", "B0", "C"] if g in ("E235", "E250", "E275", "E300", "E350", "E410") else ["BR"]
        for q in qualities:
            temp = {"BR": "room temperature (23 ± 5 °C)", "B0": "0 °C", "C": "−20 °C"}[q]
            add(f"impact_energy_min_{q}", g, group="mechanical", metric="impact_energy",
                label="Charpy V-notch impact energy", limit="min", value=impact_j, unit="J",
                original=f"{code(g)} {q}: Charpy Impact Test, {temp}, Min {impact_j} J",
                condition=f"Quality {q}, tested at {temp}" + ("; optional for BR" if q == "BR" else "")
                          + "; average of 3, none below 70%", tm=TM_IMPACT, page=page, clause="12", table="Table 3")

    t2 = page_of(SRC, "Table 2 Permissible Variation for Product Analysis")
    for key, label, v, cond in [("carbon_lt020", "Carbon", .02, "Specified carbon below 0.20%"),
                                ("carbon_ge020", "Carbon", .03, "Specified carbon 0.20% or more"),
                                ("manganese", "Manganese", .05, ""), ("sulphur", "Sulphur", .005, ""),
                                ("phosphorus", "Phosphorus", .005, ""), ("silicon", "Silicon", .05, ""),
                                ("copper", "Copper", .03, ""), ("vanadium", "Vanadium", .01, ""),
                                ("niobium", "Niobium", .01, ""), ("titanium", "Titanium", .01, "")]:
        add(f"product_variation_{key}", group="chemical", metric=f"{key.split('_')[0]}_product_variation",
            label=f"{label}: allowed variation in product analysis", limit="max", value=v, unit="%",
            original=f"{label}: {v} percent over/under the specified limit", condition=cond or "Finished product "
            "analysis vs the ladle limit", tm=TM_CHEM, page=t2, clause="8.2", table="Table 2")
    add("nitrogen_max", group="chemical", metric="nitrogen", label="Nitrogen", limit="max", value=.012, unit="%",
        original="Nitrogen content of steel shall not exceed 0.012 percent", tm=TM_CHEM, page=notes,
        clause="Table 1 Note 9", table="Table 1")
    add("microalloy_total_max", group="chemical", metric="microalloy_total", label="Total micro-alloying (Nb, V, Ti)",
        limit="max", value=.25, unit="%", original="Total micro-alloying elements shall not be more than 0.25 percent",
        tm=TM_CHEM, page=notes, clause="Table 1 Note 5", table="Table 1")
    add("alloy_total_max", group="chemical", metric="alloy_total", label="Cr, Ni, Mo and B (by agreement)",
        limit="max", value=.50, unit="%", original="shall not exceed 0.50 percent for grades from E235 to E600 and "
        "0.60 percent for grade E650", condition="E 235 to E 600; 0.60% for E 650", tm=TM_CHEM, page=notes,
        clause="Table 1 Note 6", table="Table 1")
    add("copper_bearing", group="chemical", metric="copper", label="Copper (copper-bearing 'Cu' quality)",
        limit="range", value=.20, value_max=.35, unit="%", original="Copper may be present between 0.20 percent to "
        "0.35 percent ... designated with a suffix Cu, for example E 250 Cu", condition="Only by agreement; "
        "otherwise residual copper at most 0.20%", tm=TM_CHEM, page=notes, clause="Table 1 Note 7", table="Table 1")
    add("grinding_reduction_max", group="dimensional", metric="grinding_reduction",
        label="Local thickness loss allowed when grinding out defects", limit="max", value=4, unit="%",
        original="provided the thickness is not reduced locally by more than 4 percent below the minimum specified "
                 "thickness", condition="4–7% only by agreement", clause="7.2",
        page=page_of(SRC, "not reduced locally by more than"))
    add("tensile_tests_per_cast", group="sampling", metric="samples_per_cast", label="Tensile test samples per cast",
        limit="exact", value=2, unit="count", original="Number of test samples shall be 2 from each cast/heat of same "
        "form, grade, quality and delivery condition", condition="1 if only one mother plate comes from the cast",
        tm=TM_TENSILE, clause="10.1", page=page_of(SRC, "10.1 Number of Tensile Tests"))
    add("bend_angle", group="test_condition", metric="bend_angle", label="Bend test angle", limit="exact", value=180,
        unit="°", original="the test piece at room temperature shall withstand bend through 180° ... without cracking",
        tm=TM_BEND, clause="11.3.1", page=page_of(SRC, "withstand bend through 180"))
    add("impact_min_thickness", group="test_condition", metric="impact_min_thickness",
        label="Impact test normally done on products at least", limit="min", value=12, unit="mm",
        original="Impact test shall normally be carried out on products having thickness/diameter greater than or "
                 "equal to 12 mm", condition="6–12 mm only if stated in the order, with reduced-size test pieces",
        tm=TM_IMPACT, clause="12.1", page=page_of(SRC, "greater than or equal to 12 mm"))
    add("density", group="dimensional", metric="density", label="Steel density used to calculate mass",
        limit="exact", value=7.85, unit="g/cm³", original="steel weighs 7.85 g/cm3", clause="17",
        page=page_of(SRC, "steel weighs 7.85"))
    add("marking", group="marking", metric="marking_content", label="Marking", limit="text",
        original="Each bundle/coil/product shall carry a tag or label/sticker bearing the cast number or "
                 "identification mark or lot number traceable to the cast number and the manufacturer's name or trade "
                 "mark", clause="19.1", page=page_of(SRC, "shall carry a tag or label/sticker"))
    add("no_rerolled", group="scope", metric="rerolled_material", label="Re-rolled material", limit="text",
        original="Material produced by re-rolling finished products (virgin or used or scrap), or by rolling material "
                 "for which the metallurgical history is not fully documented or not known, are not acceptable",
        clause="6.3", page=page_of(SRC, "re-rolling finished"))

    grades = [{"id": f"grade:{F}:{g}", "standard_id": STD, "code": code(g),
               "plain_description": GRADE_TEXT[g] + (" Qualities A, BR, B0, C." if g in MECH and
                                                     g < "E450" else " Qualities A and BR."),
               "added_by": "", "status": "current", "source_id": SRC, "page": str(page_of(SRC, "5 DESIGNATION AND "
                                                                                      "GRADES")), "clause": "5"}
              for g in CHEM]
    std = {"id": STD, "is_number": "IS 2062", "part": "1", "year": "2025",
           "title": "Structural steel — Part 1 Hot rolled medium and high tensile steel", "category": "steel",
           "plain_name": "Structural steel (beams, angles, channels, plates): E 250, E 350, ...", "kind": "product",
           "status": "current",
           "summary": "The Indian Standard for hot-rolled structural steel used in buildings, bridges and fabrication: "
                      "plates, sheets, angles, beams, channels, flats and bars. Eleven grades from E 235 to E 650 "
                      "(the number is the minimum yield strength in MPa), each in qualities A, BR, B0 or C that set "
                      "the impact-test requirement. It sets chemistry and weldability (carbon equivalent), strength "
                      "by thickness, elongation, bend and impact tests, and marking. The 2025 edition replaces "
                      "IS 2062:2011 and adds E 235 and E 500.",
           "source_id": SRC}
    tms = [
        {"id": TM_TENSILE, "standard_id": "", "title": "Tensile test of metals (IS 1608 Part 1)",
         "plain_summary": "A test piece is pulled until it breaks to measure yield strength, tensile strength and "
                          "elongation.", "source_id": SRC, "page": str(page_of(SRC, "10.2 Tensile Test Pieces")),
         "clause": "10.2"},
        {"id": TM_BEND, "standard_id": "", "title": "Bend test of metals (IS 1599)",
         "plain_summary": "A test piece is bent through 180° around a former of set diameter; it passes if it does "
                          "not crack.", "source_id": SRC, "page": str(page_of(SRC, "11.3 Bend Test")),
         "clause": "11.3"},
        {"id": TM_IMPACT, "standard_id": "", "title": "Charpy V-notch impact test (IS 1757 Part 1)",
         "plain_summary": "A notched bar is broken by a swinging hammer at a set temperature; the energy absorbed (J) "
                          "shows toughness, especially in cold conditions.", "source_id": SRC,
         "page": str(page_of(SRC, "V-notch test")), "clause": "12.2"},
        {"id": TM_CHEM, "standard_id": "", "title": "Chemical analysis of steel (IS 228 / IS 8811)",
         "plain_summary": "Laboratory analysis of a sample taken while casting (ladle) or from the finished product.",
         "source_id": SRC, "page": str(page_of(SRC, "8.1 Ladle Analysis")), "clause": "8"},
    ]
    write_folder(F, {"standards": [std], "grades": grades, "requirements": rows, "test_methods": tms})

    # IS 2062:2011, superseded: light record (D-42)
    old = "IS-2062-2011"
    write_folder(old, {
        "standards": [{"id": f"std:{old}", "is_number": "IS 2062", "part": "", "year": "2011",
                       "title": "Hot rolled medium and high tensile structural steel — Specification",
                       "plain_name": "Structural steel, 2011 edition (superseded)", "category": "steel",
                       "kind": "product", "status": "superseded",
                       "summary": "Earlier edition of the structural steel standard, replaced by IS 2062 (Part 1):"
                                  "2025, which adds grades E 235 and E 500 and revises the chemistry and mechanical "
                                  "tables. Kept for history; its tables are not transcribed (D-42).",
                       "source_id": f"src:{old}"}],
        "links": [{"from_id": f"std:{old}", "rel": "SUPERSEDED_BY", "to_id": STD, "valid_from": "2025",
                   "valid_until": "", "source_id": SRC, "clause": "Foreword",
                   "note": "Eighth revision; the 2011 text was the seventh"}],
    })


def words_key(words):
    return (words.replace("≤ ", "upto").replace("> ", "over").replace(" to ≤ ", "_").replace(" to ", "_")
            .replace(" mm", "").replace(" ", ""))


def is_432_1():
    f = "IS-432-1-2026"
    std, src = f"std:{f}", f"src:{f}"
    rows = []
    t1 = page_of(src, "Table 1 Mechanical Properties of Bars")

    def add(key, grade=None, **kw):
        rows.append(req(std, f"req:{f}:{grade or '-general'}:{key}", grade_id=f"grade:{f}:{grade}" if grade else "",
                        source=src, **kw))

    table = {
        "MS-I": [(None, 20, "up to and including 20 mm", 410, 250), (20, 50, "over 20 mm, up to and including 50 mm",
                                                                       410, 240)],
        "MS-II": [(None, 20, "up to and including 20 mm", 370, 225), (20, 50, "over 20 mm, up to and including 50 mm",
                                                                        370, 215)],
        "MT": [(None, 16, "up to and including 16 mm", 540, 350), (16, 32, "over 16 mm, up to and including 32 mm",
                                                                    540, 340),
               (32, 50, "over 32 mm, up to and including 50 mm", 510, 330)],
    }
    elong = {"MS-I": 23, "MS-II": 23, "MT": 20}
    names = {"MS-I": "Mild Steel Grade I", "MS-II": "Mild Steel Grade II", "MT": "Medium Tensile Steel"}
    for g, bands in table.items():
        for lo, hi, words, uts, ys in bands:
            k = f"upto{hi}" if lo is None else f"{lo}_{hi}"
            common = dict(condition=f"Bar size {words}", size_min=lo, size_max=hi, tm=TM_TENSILE, page=t1,
                          clause="9.1", table="Table 1")
            add(f"tensile_strength_min_{k}", g, group="mechanical", metric="tensile_strength",
                label="Ultimate tensile stress", limit="min", value=uts, unit="MPa",
                original=f"{names[g]}, bars {words}: Ultimate Tensile Stress, Min {uts}", **common)
            add(f"yield_stress_min_{k}", g, group="mechanical", metric="yield_stress", label="Yield stress",
                limit="min", value=ys, unit="MPa", original=f"{names[g]}, bars {words}: Yield Stress, Min {ys}",
                **common)
        add("elongation_min", g, group="mechanical", metric="elongation", label="Elongation at break", limit="min",
            value=elong[g], unit="%", original=f"{names[g]}: Elongation, Percent, Min {elong[g]}",
            condition="Gauge length 5.65√So; all sizes", tm=TM_TENSILE, page=t1, clause="9.1", table="Table 1")
    chem_page = page_of(src, "5 MANUFACTURE AND CHEMICAL")
    for g, des in (("MS-I", "E250"), ("MS-II", "E250"), ("MT", "E410")):
        add("chemistry", g, group="chemical", metric="chemistry_reference", label="Chemical composition",
            limit="text", original=f"shall have the chemical composition in accordance with the requirements of Steel "
                                   f"Designation {code(des)} of IS 2062", condition=f"See IS 2062 grade {code(des)}",
            tm=TM_CHEM, page=chem_page, clause="5.1" if des == "E250" else "5.2")
    add("nominal_sizes", group="dimensional", metric="nominal_sizes", label="Standard bar sizes", limit="text",
        original="5, 6, 8, 10, 12, 16, 20, 22, 25, 28, 32, 36, 40, 45 and 50 mm (diameter of round bars or side of "
                 "square bars); mass as per IS 1732; tolerances as per IS 1852", clause="7–8",
        page=page_of(src, "7 NOMINAL SIZES AND MASS"))
    add("retest_rule", group="sampling", metric="retest_rule", label="Retest after a failure", limit="text",
        original="two further samples shall be selected for testing in respect of each failure ... If the test piece "
                 "from either of these additional samples fail, the material ... shall be considered as not having "
                 "complied", clause="10.4", page=page_of(src, "10.4 Retest"))
    add("identification", group="marking", metric="marking_content", label="Identifying the grade", limit="text",
        original="The medium tensile steel bars shall be suitably marked to identify them from mild steel bars. Mild "
                 "steel bars Grade I and Grade II shall have distinctive identification tags.", clause="12.2",
        page=page_of(src, "suitably marked to identify them"))
    grade_page = page_of(src, "4 TYPES AND GRADES")
    gtext = {"MS-I": "Plain mild steel bar, Grade I: yield at least 250 MPa (240 MPa above 20 mm).",
             "MS-II": "Plain mild steel bar, Grade II: yield at least 225 MPa (215 MPa above 20 mm).",
             "MT": "Plain medium tensile steel bar: yield at least 350 MPa up to 16 mm."}
    grades = [{"id": f"grade:{f}:{g}", "standard_id": std, "code": names[g], "plain_description": gtext[g],
               "added_by": "", "status": "current", "source_id": src, "page": str(grade_page), "clause": "4"}
              for g in table]
    s = {"id": std, "is_number": "IS 432", "part": "1", "year": "2026",
         "title": "Mild steel and medium tensile steel bars and cold reduced steel wires for concrete reinforcement — "
                  "Specification: Part 1 Mild steel and medium tensile steel bars",
         "plain_name": "Plain (smooth) mild steel reinforcement bars", "category": "steel", "kind": "product",
         "status": "current",
         "summary": "The Indian Standard for plain round or square mild steel and medium tensile steel bars used as "
                    "concrete reinforcement (the older alternative to ribbed TMT bars). Three grades with minimum "
                    "tensile and yield strength by bar size; chemistry follows IS 2062 E 250 or E 410. The 2026 "
                    "edition replaces IS 432 (Part 1):1982.", "source_id": src}
    write_folder(f, {"standards": [s], "grades": grades, "requirements": rows})


if __name__ == "__main__":
    is_2062_1()
    is_432_1()
    print("wrote IS-2062-1-2025, IS-2062-2011, IS-432-1-2026")
