"""Transcription of IS 1786:2008 (TMT / reinforcement bars) as amended by A2, A3 and A4.

Dataset step 5 (D-49): Claude typed the source tables below exactly as printed; this script only
expands them into the CSV rows of docs/08-schema.md. Run from the repo root:

    python3 -I data/transcribe/IS-1786-2008.py

Pages are PDF page numbers of the files in data/raw (as in data/extracted), not printed page numbers.
Values checked by eye against page images are marked in review_note (D-41).
"""

import csv
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "csv" / "IS-1786-2008"

STD = "std:IS-1786-2008"
S2008 = "src:IS-1786-2008"
SA2 = "src:IS-1786-2008-A2"
SA3 = "src:IS-1786-2008-A3"
SA4 = "src:IS-1786-2008-A4"
SPM = "src:BIS-PM-IS-1786-Rev4-2020"
SQCO = "src:SO-3716E-2024-Steel-QCO"
A3 = "amd:IS-1786-2008:A3"
A4 = "amd:IS-1786-2008:A4"

TM_TENSILE = "tm:IS-1786-2008:tensile"
TM_BEND = "tm:IS-1786-2008:bend"
TM_REBEND = "tm:IS-1786-2008:rebend"
TM_CHEM = "tm:IS-1786-2008:chemical"
TM_PULLOUT = "tm:IS-1786-2008:pullout"
TM_MASS = "tm:IS-1786-2008:mass"

REQ_FIELDS = [
    "id", "standard_id", "grade_id", "group", "metric", "metric_label", "limit_type", "value", "value_max", "unit",
    "original_text", "condition", "size_min_mm", "size_max_mm", "age_h", "formula", "amended_by", "history",
    "test_method_id", "source_id", "page", "clause", "table", "review", "review_note",
]

# ---------------------------------------------------------------- grades (A3 cl. 1.1)
GRADES = ["Fe415", "Fe415D", "Fe415S", "Fe500", "Fe500D", "Fe500S", "Fe550", "Fe550D", "Fe600", "Fe650", "Fe700"]
ORIGINAL_2008 = {"Fe415", "Fe415D", "Fe500", "Fe500D", "Fe550", "Fe550D", "Fe600"}
GRADE_TEXT = {
    "Fe415": "Basic grade: yield strength at least 415 MPa.",
    "Fe415D": "Yield strength at least 415 MPa, with more stretch before breaking (D = higher ductility).",
    "Fe415S": "Yield strength 415–540 MPa with the highest ductility (S = special, e.g. earthquake zones).",
    "Fe500": "Yield strength at least 500 MPa.",
    "Fe500D": "Yield strength at least 500 MPa with higher ductility; widely used in houses and buildings.",
    "Fe500S": "Yield strength 500–650 MPa with the highest ductility (S = special, e.g. earthquake zones).",
    "Fe550": "Yield strength at least 550 MPa.",
    "Fe550D": "Yield strength at least 550 MPa with higher ductility.",
    "Fe600": "Yield strength at least 600 MPa.",
    "Fe650": "Yield strength at least 650 MPa (added in 2017).",
    "Fe700": "Yield strength at least 700 MPa (added in 2017).",
}


def code(g: str) -> str:
    return g.replace("Fe", "Fe ")


# ---------------------------------------------------------------- chemistry, A3 cl. 4.2 (PDF p.1); None = "–"
CHEM_A3 = {  # carbon, sulphur, phosphorus, S+P, carbon equivalent
    "Fe415": (0.30, 0.060, 0.060, 0.110, None),
    "Fe415D": (0.30, 0.045, 0.045, 0.085, 0.50),
    "Fe415S": (0.25, 0.040, 0.040, 0.075, 0.56),
    "Fe500": (0.30, 0.055, 0.055, 0.105, None),
    "Fe500D": (0.25, 0.040, 0.040, 0.075, 0.50),
    "Fe500S": (0.32, 0.040, 0.040, 0.075, 0.61),
    "Fe550": (0.30, 0.055, 0.055, 0.100, None),
    "Fe550D": (0.25, 0.040, 0.040, 0.075, 0.61),
    "Fe600": (0.30, 0.040, 0.040, 0.075, None),
    "Fe650": (0.32, 0.040, 0.040, 0.075, None),
    "Fe700": (0.32, 0.040, 0.040, 0.075, None),
}
# 2008 cl. 4.2 (PDF p.4), for history
CHEM_2008 = {
    "Fe415": (0.30, 0.060, 0.060, 0.110),
    "Fe415D": (0.25, 0.045, 0.045, 0.085),
    "Fe500": (0.30, 0.055, 0.055, 0.105),
    "Fe500D": (0.25, 0.040, 0.040, 0.075),
    "Fe550": (0.30, 0.055, 0.050, 0.100),
    "Fe550D": (0.25, 0.040, 0.040, 0.075),
    "Fe600": (0.30, 0.040, 0.040, 0.075),
}
CHEM_METRICS = [
    ("carbon", "Carbon"),
    ("sulphur", "Sulphur"),
    ("phosphorus", "Phosphorus"),
    ("sulphur_phosphorus", "Sulphur + phosphorus"),
]
CE_FORMULA = "CE = C + Mn/6 + (Cr + Mo + V)/5 + (Ni + Cu)/15"

# ---------------------------------------------------------------- Table 3, A3 (PDF p.2)
# yield min, yield max, TS/YS ratio min, TS min, elongation min, uniform elongation min
MECH_A3 = {
    "Fe415": (415.0, None, 1.10, 485, 14.5, None),
    "Fe415D": (415.0, None, 1.12, 500, 18.0, 5),
    "Fe415S": (415.0, 540.0, 1.25, None, 18.0, 8),
    "Fe500": (500.0, None, 1.08, 545, 12.0, None),
    "Fe500D": (500.0, None, 1.10, 565, 16.0, 5),
    "Fe500S": (500.0, 650.0, 1.25, None, 16.0, 8),
    "Fe550": (550.0, None, 1.06, 585, 10.0, None),
    "Fe550D": (550.0, None, 1.08, 600, 14.5, 5),
    "Fe600": (600.0, None, 1.06, 660, 10.0, None),
    "Fe650": (650.0, None, 1.06, 700, 10.0, None),
    "Fe700": (700.0, None, 1.06, 770, 10.0, None),
}
# 2008 Table 3 (PDF p.8): TS at least x percent more than the actual yield stress
TS_2008_PERCENT = {"Fe415": 10, "Fe415D": 12, "Fe500": 8, "Fe500D": 10, "Fe550": 6, "Fe550D": 8, "Fe600": 6}

# ---------------------------------------------------------------- Table 4 bend mandrel (A3 p.2): (<=20 mm, >20 mm), x nominal size
BEND_A3 = {
    "Fe415": (3, 4), "Fe415D": (2, 3), "Fe415S": (2, 3), "Fe500": (4, 5), "Fe500D": (3, 4), "Fe500S": (3, 4),
    "Fe550": (5, 6), "Fe550D": (4, 5), "Fe600": (5, 6), "Fe650": (6, 7), "Fe700": (7, 8),
}
# cl. 9.4.1 rebend mandrel (A3 p.3): (<=10 mm, >10 mm)
REBEND_A3 = {
    "Fe415": (5, 7), "Fe500": (5, 7), "Fe415D": (4, 6), "Fe500D": (4, 6), "Fe415S": (4, 6), "Fe500S": (4, 6),
    "Fe550": (7, 9), "Fe600": (7, 9), "Fe550D": (6, 7), "Fe650": (7, 9), "Fe700": (7, 9),
}

# ---------------------------------------------------------------- Table 1 (2008 PDF p.7): size mm -> (area mm2, kg/m)
TABLE1 = {
    4: (12.6, 0.099), 5: (19.6, 0.154), 6: (28.3, 0.222), 8: (50.3, 0.395), 10: (78.6, 0.617),
    12: (113.1, 0.888), 16: (201.2, 1.58), 20: (314.3, 2.47), 25: (491.1, 3.85), 28: (615.8, 4.83),
    32: (804.6, 6.31), 36: (1018.3, 7.99), 40: (1257.2, 9.86),
}
# Table 2 (2008 PDF p.7): (label, size_min excl., size_max incl.) -> batch ±, individual −, coil ±
TABLE2 = [
    ("up_to_10", "Up to and including 10 mm", None, 10, 7, 8, 8),
    ("10_to_16", "Over 10 mm up to and including 16 mm", 10, 16, 5, 6, 6),
    ("over_16", "Over 16 mm", 16, None, 3, 4, 4),
]


def num(x):
    if x is None:
        return ""
    return f"{x:g}" if isinstance(x, float) else str(x)


def req(rid, *, grade=None, group, metric, label, limit, value=None, value_max=None, unit="", original, condition="",
        size_min=None, size_max=None, age=None, formula="", amended_by="", history="", tm="", source, page, clause,
        table="", review="", note=""):
    return {
        "id": rid, "standard_id": STD, "grade_id": f"grade:IS-1786-2008:{grade}" if grade else "", "group": group,
        "metric": metric, "metric_label": label, "limit_type": limit, "value": num(value), "value_max": num(value_max),
        "unit": unit, "original_text": original, "condition": condition, "size_min_mm": num(size_min),
        "size_max_mm": num(size_max), "age_h": num(age), "formula": formula, "amended_by": amended_by,
        "history": history, "test_method_id": tm, "source_id": source, "page": str(page), "clause": clause,
        "table": table, "review": review, "review_note": note,
    }


def build_requirements():
    rows = []
    for g in GRADES:
        rp = f"req:IS-1786-2008:{g}"
        c, s, p, sp, ce = CHEM_A3[g]
        old = CHEM_2008.get(g)
        for i, (metric, label) in enumerate(CHEM_METRICS):
            v = (c, s, p, sp)[i]
            dp = 2 if metric == "carbon" else 3  # decimals as printed
            hist = ""
            if old is None:
                hist = "Grade added by Amendment 3 (2017)."
            elif old[i] != v:
                hist = f"Before A3: {old[i]:.{dp}f} (2008, cl. 4.2)."
            review, note = "", ""
            if g == "Fe415D" and metric == "carbon":
                review = "checked"
                note = ("A3 raised this from 0.25 to 0.30 while the other D grades stay at 0.25. Matches the printed "
                        "A3 table (checked on the page image). Owner decided 2026-12-11: keep 0.30 as published.")
            if g == "Fe500S" and metric == "carbon":
                review = "flagged"
                note = ("0.32 is higher than Fe 500 / Fe 500D (0.30 / 0.25) although S grades are stricter elsewhere. "
                        "Matches the printed A3 table (checked on the page image).")
            rows.append(req(f"{rp}:{metric}_max", grade=g, group="chemical", metric=metric, label=label, limit="max",
                            value=v, unit="%", original=f"{label}, percent, maximum ({code(g)}): {v:.{dp}f}",
                            condition="Ladle analysis", amended_by=A3, history=hist, tm=TM_CHEM, source=SA3, page=1,
                            clause="4.2", review=review, note=note))
        if ce is not None:
            rows.append(req(f"{rp}:carbon_equivalent_max", grade=g, group="chemical", metric="carbon_equivalent",
                            label="Carbon equivalent (weldability)", limit="max", value=ce, unit="%",
                            original=f"Carbon equivalent ({code(g)}): {ce:.2f}", formula=CE_FORMULA, amended_by=A3,
                            history="Before A3 (2008, cl. 4.2 Note 1): CE max 0.53 when microalloys/low alloys are "
                                    "used, 0.42 when not, for every grade.",
                            tm=TM_CHEM, source=SA3, page=1, clause="4.2"))

        ys, ys_max, ratio, ts, el, uel = MECH_A3[g]
        new_grade = "Grade added by Amendment 3 (2017)." if g not in ORIGINAL_2008 else ""
        rows.append(req(f"{rp}:yield_stress_min", grade=g, group="mechanical", metric="yield_stress",
                        label="Yield strength (0.2% proof stress)", limit="min", value=ys, unit="MPa",
                        original=f"0.2 percent proof stress/yield stress, Min, N/mm2: {ys:.1f}", amended_by=A3,
                        history=new_grade, tm=TM_TENSILE, source=SA3, page=2, clause="8.1", table="Table 3"))
        if ys_max is not None:
            rows.append(req(f"{rp}:yield_stress_max", grade=g, group="mechanical", metric="yield_stress",
                            label="Yield strength (0.2% proof stress)", limit="max", value=ys_max, unit="MPa",
                            original=f"0.2 percent proof stress/yield stress, Max, N/mm2: {ys_max:.1f}", amended_by=A3,
                            history=new_grade, tm=TM_TENSILE, source=SA3, page=2, clause="8.1", table="Table 3"))
        ratio_hist = new_grade
        if g in TS_2008_PERCENT:
            ratio_hist = (f"Before A3 (2008 Table 3): tensile strength at least {TS_2008_PERCENT[g]} percent more "
                          f"than the actual yield stress" + (f", and not less than {ts} N/mm2." if ts else "."))
        rows.append(req(f"{rp}:ts_ys_ratio_min", grade=g, group="mechanical", metric="ts_ys_ratio",
                        label="Tensile strength / yield strength ratio", limit="min", value=ratio, unit="ratio",
                        original=f"TS/YS ratio ≥ {ratio:.2f}" + (f" (but TS not less than {ts} N/mm2)" if ts else ""),
                        condition="Ratio of tensile strength to the actual yield strength of the test piece",
                        amended_by=A3, history=ratio_hist, tm=TM_TENSILE, source=SA3, page=2, clause="8.1",
                        table="Table 3"))
        if ts is not None:
            rows.append(req(f"{rp}:tensile_strength_min", grade=g, group="mechanical", metric="tensile_strength",
                            label="Tensile strength", limit="min", value=ts, unit="MPa",
                            original=f"but TS not less than {ts} N/mm2", amended_by=A3, history=new_grade,
                            tm=TM_TENSILE, source=SA3, page=2, clause="8.1", table="Table 3"))
        rows.append(req(f"{rp}:elongation_min", grade=g, group="mechanical", metric="elongation",
                        label="Elongation at break", limit="min", value=el, unit="%",
                        original=f"Elongation, percent, Min, on gauge length 5.65√A: {el:.1f}",
                        condition="Gauge length 5.65√A (A = cross-sectional area of the test piece)", amended_by=A3,
                        history=new_grade, tm=TM_TENSILE, source=SA3, page=2, clause="8.1", table="Table 3"))
        if uel is not None:
            rows.append(req(f"{rp}:uniform_elongation_min", grade=g, group="mechanical", metric="uniform_elongation",
                            label="Total elongation at maximum force", limit="min", value=uel, unit="%",
                            original=f"Total elongation at maximum force, percent, minimum: {uel}",
                            condition="Tested only when the buyer specifies it", amended_by=A3, history=new_grade,
                            tm=TM_TENSILE, source=SA3, page=2, clause="8.1", table="Table 3"))

        small, large = BEND_A3[g]
        rows.append(req(f"{rp}:bend_mandrel_upto20", grade=g, group="mechanical", metric="bend_mandrel_diameter",
                        label="Bend test mandrel diameter", limit="exact", value=small, unit="×d",
                        original=f"Up to and including 20 mm: {small}ɸ", condition="Bar size up to and including 20 mm",
                        size_max=20, amended_by=A4, history="Table replaced by A3 (2017); A4 (2019) removed 'Maximum'/"
                        "'Minimum' from its headings.", tm=TM_BEND, source=SA3, page=2, clause="9.3", table="Table 4"))
        rows.append(req(f"{rp}:bend_mandrel_over20", grade=g, group="mechanical", metric="bend_mandrel_diameter",
                        label="Bend test mandrel diameter", limit="exact", value=large, unit="×d",
                        original=f"Over 20 mm: {large}ɸ", condition="Bar size over 20 mm", size_min=20, amended_by=A4,
                        history="Table replaced by A3 (2017); A4 (2019) removed 'Maximum'/'Minimum' from its headings.",
                        tm=TM_BEND, source=SA3, page=2, clause="9.3", table="Table 4"))
        small, large = REBEND_A3[g]
        rows.append(req(f"{rp}:rebend_mandrel_upto10", grade=g, group="mechanical", metric="rebend_mandrel_diameter",
                        label="Rebend test mandrel diameter", limit="exact", value=small, unit="×d",
                        original=f"Up to and including 10 mm: {small} ɸ", condition="Bar size up to and including 10 mm",
                        size_max=10, amended_by=A4, history="Replaced by A3 (2017); A4 (2019) removed 'Minimum' from "
                        "the headings.", tm=TM_REBEND, source=SA3, page=3, clause="9.4.1"))
        rows.append(req(f"{rp}:rebend_mandrel_over10", grade=g, group="mechanical", metric="rebend_mandrel_diameter",
                        label="Rebend test mandrel diameter", limit="exact", value=large, unit="×d",
                        original=f"Over 10 mm: {large} ɸ", condition="Bar size over 10 mm", size_min=10, amended_by=A4,
                        history="Replaced by A3 (2017); A4 (2019) removed 'Minimum' from the headings.", tm=TM_REBEND,
                        source=SA3, page=3, clause="9.4.1"))

    gp = "req:IS-1786-2008:-general"
    vis = "Checked on the page image (scan)."
    for size, (area, mass) in TABLE1.items():
        rows.append(req(f"{gp}:nominal_area_{size}mm", group="dimensional", metric="nominal_area",
                        label="Nominal cross-sectional area", limit="exact", value=area, unit="mm²",
                        original=f"{size} mm: {area} mm2", condition=f"Bar size {size} mm", size_min=size,
                        size_max=size, source=S2008, page=7, clause="6.2", table="Table 1", note=vis))
        rows.append(req(f"{gp}:nominal_mass_{size}mm", group="dimensional", metric="nominal_mass",
                        label="Nominal mass per metre", limit="exact", value=mass, unit="kg/m",
                        original=f"{size} mm: {mass} kg per metre", condition=f"Bar size {size} mm", size_min=size,
                        size_max=size, tm=TM_MASS, source=S2008, page=7, clause="6.2", table="Table 1", note=vis))
    for key, words, smin, smax, batch, indiv, coil in TABLE2:
        common = dict(condition=f"Bar size {words.lower()}", size_min=smin, size_max=smax, tm=TM_MASS, source=S2008,
                      page=7, clause="7.2.2", table="Table 2", note=vis)
        rows.append(req(f"{gp}:mass_tolerance_batch_{key}", group="dimensional", metric="mass_tolerance_batch",
                        label="Mass tolerance, batch", limit="range", value=-batch, value_max=batch, unit="%",
                        original=f"{words}: batch ±{batch} percent", **common))
        rows.append(req(f"{gp}:mass_tolerance_individual_{key}", group="dimensional",
                        metric="mass_tolerance_individual", label="Mass tolerance, individual sample", limit="min",
                        value=-indiv, unit="%",
                        original=f"{words}: individual sample −{indiv} percent (plus tolerance not specified)",
                        **common))
        rows.append(req(f"{gp}:mass_tolerance_coil_{key}", group="dimensional", metric="mass_tolerance_coil",
                        label="Mass tolerance, individual sample from a coil", limit="range", value=-coil,
                        value_max=coil, unit="%", original=f"{words}: individual sample for coils ±{coil} percent",
                        **common))

    for metric, label, v in [("carbon", "Carbon", 0.02), ("sulphur", "Sulphur", 0.005),
                             ("phosphorus", "Phosphorus", 0.005), ("sulphur_phosphorus", "Sulphur + phosphorus", 0.010)]:
        rows.append(req(f"{gp}:product_analysis_{metric}_variation_max", group="chemical",
                        metric=f"{metric}_product_variation", label=f"{label}: allowed excess in product analysis",
                        limit="max", value=v, unit="%", original=f"{label}: {v} percent over the specified maximum",
                        condition="Product (check) analysis of the finished bar, over the ladle limit", tm=TM_CHEM,
                        source=S2008, page=5, clause="4.2.1", note=vis))
    rows += [
        req(f"{gp}:nitrogen_max", group="chemical", metric="nitrogen", label="Nitrogen", limit="max", value=0.012,
            unit="%", original="Nitrogen content of the steel should not exceed 0.012 percent (120 ppm)",
            amended_by=A3, history="2008 Note 4 had the same 0.012 percent limit without the 0.025 allowance.",
            tm=TM_CHEM, source=SA3, page=1, clause="4.2 Note 4"),
        req(f"{gp}:nitrogen_max_with_binders", group="chemical", metric="nitrogen", label="Nitrogen", limit="max",
            value=0.025, unit="%", original="Higher nitrogen contents upto 0.025 percent (250 ppm) may be permissible",
            condition="Only if enough nitrogen-binding elements (Nb, V, Ti, Al) are present",
            formula="(N − 120) < Al_free/10 + (Ti + V)/7 + Nb/14, all in ppm", amended_by=A3, tm=TM_CHEM,
            source=SA3, page=1, clause="4.2 Note 4"),
        req(f"{gp}:microalloy_total_max", group="chemical", metric="microalloy_total",
            label="Total microalloying elements (Nb, V, B, Ti)", limit="max", value=0.30, unit="%",
            original="the total contents shall not exceed 0.30 percent",
            condition="When Nb, V, B or Ti are added; the maker must certify it", amended_by=A3, tm=TM_CHEM,
            source=SA3, page=1, clause="4.2 Note 2"),
        req(f"{gp}:low_alloy_total_min", group="chemical", metric="low_alloy_total",
            label="Total alloying elements in low-alloy steel (Cr, Cu, Ni, Mo, P)", limit="min", value=0.40, unit="%",
            original="the total content of these elements shall not be less than 0.40 percent",
            condition="Only for low-alloy (corrosion-resistant) steel", amended_by=A3, tm=TM_CHEM, source=SA3,
            page=1, clause="4.2 Note 3"),
        req(f"{gp}:low_alloy_phosphorus_max", group="chemical", metric="phosphorus", label="Phosphorus",
            limit="max", value=0.12, unit="%", original="when phosphorous is used, it shall not exceed 0.12 percent",
            condition="Only for low-alloy steel using phosphorus; carbon is then limited to 0.15 percent",
            amended_by=A3, tm=TM_CHEM, source=SA3, page=1, clause="4.2 Note 3"),
        req(f"{gp}:low_alloy_carbon_max", group="chemical", metric="carbon", label="Carbon", limit="max", value=0.15,
            unit="%", original="the carbon shall be restricted to 0.15 percent",
            condition="Only for low-alloy steel whose phosphorus exceeds the cl. 4.2 limit", amended_by=A3,
            tm=TM_CHEM, source=SA3, page=1, clause="4.2 Note 3"),
        req(f"{gp}:unworked_end_length_max", group="dimensional", metric="unworked_end_length",
            label="Unworked length at each end", limit="max", value=100, unit="mm",
            original="shall not exceed 100 mm or 4 times the nominal diameter, whichever is greater",
            condition="Cold-worked bars; the limit is 4 × diameter when that is larger",
            formula="max(100 mm, 4 × d)", source=S2008, page=5, clause="4.3.2"),
        req(f"{gp}:rib_area_upto10", group="dimensional", metric="rib_area", label="Mean projected rib area per mm",
            limit="min", value=0.12, unit="×d mm²/mm", original="0.12 ɸ for ɸ ≤ 10 mm",
            condition="Bar size up to and including 10 mm", size_max=10, formula="0.12 × d", source=S2008, page=5,
            clause="5.2", note=vis),
        req(f"{gp}:rib_area_10_to_16", group="dimensional", metric="rib_area", label="Mean projected rib area per mm",
            limit="min", value=0.15, unit="×d mm²/mm", original="0.15 ɸ for 10 mm < ɸ ≤ 16 mm",
            condition="Bar size over 10 mm up to and including 16 mm", size_min=10, size_max=16, formula="0.15 × d",
            source=S2008, page=5, clause="5.2", note=vis),
        req(f"{gp}:rib_area_over16", group="dimensional", metric="rib_area", label="Mean projected rib area per mm",
            limit="min", value=0.17, unit="×d mm²/mm", original="0.17 ɸ for ɸ > 16 mm",
            condition="Bar size over 16 mm", size_min=16, formula="0.17 × d", source=S2008, page=5, clause="5.2",
            note=vis),
        req(f"{gp}:transverse_rib_share_min", group="dimensional", metric="transverse_rib_share",
            label="Share of rib area from transverse ribs", limit="min", value=0.333, unit="ratio",
            original="The mean projected area of transverse ribs alone shall be not less than one-third of the "
                     "values given above", source=S2008, page=5, clause="5.2", note="One-third stored as 0.333."),
        req(f"{gp}:bond_strength_gain_slip_0025", group="mechanical", metric="bond_strength_gain",
            label="Bond strength gain over a plain bar", limit="min", value=40, unit="%",
            original="shall exceed that of a plain round bar of the same nominal size by 40 percent",
            condition="Pull-out test, at 0.025 mm slip; alternative to the rib-area check (cl. 5.1)", tm=TM_PULLOUT,
            source=S2008, page=6, clause="5.7"),
        req(f"{gp}:bond_strength_gain_slip_025", group="mechanical", metric="bond_strength_gain",
            label="Bond strength gain over a plain bar", limit="min", value=80, unit="%",
            original="… and 80 percent respectively", condition="Pull-out test, at 0.25 mm slip", tm=TM_PULLOUT,
            source=S2008, page=6, clause="5.7"),
        req(f"{gp}:nominal_sizes", group="dimensional", metric="nominal_sizes", label="Standard bar sizes",
            limit="text", original="4, 5, 6, 8, 10, 12, 16, 20, 25, 28, 32, 36, 40 mm; other sizes by agreement",
            source=S2008, page=6, clause="6.1", review="flagged",
            note="The 2008 list stops at 40 mm, but the Product Manual (Rev 4, 2020) also lists 45 and 50 mm, "
                 "probably added by Amendment 1, which we don't have."),
        req(f"{gp}:cut_length_tolerance", group="dimensional", metric="cut_length_tolerance",
            label="Cut-length tolerance", limit="range", value=-25, value_max=75, unit="mm",
            original="each bar/wire shall be cut within deviations of +75/−25 mm on the specified length",
            condition="Bars ordered cut to a specified length", source=S2008, page=7, clause="7.1", note=vis),
        req(f"{gp}:cut_length_tolerance_min_length", group="dimensional", metric="cut_length_tolerance",
            label="Cut-length tolerance", limit="range", value=0, value_max=50, unit="mm",
            original="if minimum lengths are specified, the deviations shall be +50/−0 mm",
            condition="Bars ordered to a minimum length", source=S2008, page=7, clause="7.1", note=vis),
        req(f"{gp}:steel_density", group="dimensional", metric="density", label="Steel density used for mass",
            limit="exact", value=0.00785, unit="kg/mm²/m",
            original="the density of steel shall be taken as 0.00785 kg/mm2 of the cross-sectional area per metre",
            tm=TM_MASS, source=S2008, page=7, clause="7.2.1", note=vis),
        req(f"{gp}:samples_per_cast_small", group="sampling", metric="samples_per_cast",
            label="Test samples per cast", limit="min", value=2, unit="count",
            original="For casts/heats below 100 tonnes: 2 per cast", condition="Cast below 100 tonnes",
            source=S2008, page=10, clause="11.1"),
        req(f"{gp}:samples_per_cast_large", group="sampling", metric="samples_per_cast",
            label="Test samples per cast", limit="min", value=3, unit="count",
            original="For casts of 100 tonnes or more: 3 per cast", condition="Cast of 100 tonnes or more",
            source=S2008, page=10, clause="11.1"),
        req(f"{gp}:test_piece_ageing_temp_max", group="test_condition", metric="ageing_temperature",
            label="Artificial ageing of test pieces: temperature", limit="max", value=100, unit="°C",
            original="artificial ageing at a temperature not exceeding 100°C and for a period not exceeding 2 h",
            tm=TM_TENSILE, source=S2008, page=9, clause="9.1.3"),
        req(f"{gp}:test_piece_ageing_time_max", group="test_condition", metric="ageing_time",
            label="Artificial ageing of test pieces: time", limit="max", value=2, unit="h",
            original="for a period not exceeding 2 h", tm=TM_TENSILE, source=S2008, page=9, clause="9.1.3"),
        req(f"{gp}:rebend_first_angle", group="test_condition", metric="rebend_first_angle",
            label="Rebend test: first bend angle", limit="exact", value=135, unit="°",
            original="bent to an included angle of 135°", tm=TM_REBEND, source=S2008, page=9, clause="9.4"),
        req(f"{gp}:rebend_boil_time", group="test_condition", metric="rebend_ageing_time",
            label="Rebend test: time in boiling water", limit="exact", value=30, unit="min",
            original="aged by keeping in boiling water (100°C) for 30 min", tm=TM_REBEND, source=S2008, page=9,
            clause="9.4"),
        req(f"{gp}:rebend_back_angle", group="test_condition", metric="rebend_back_angle",
            label="Rebend test: bent back to angle", limit="exact", value=157.5, unit="°",
            original="bent back to have an included angle of 157½°", tm=TM_REBEND, source=S2008, page=9,
            clause="9.4", note="OCR reads '157Yz'; the figure on page 10 confirms 157.5°."),
        req(f"{gp}:marking_interval_max", group="marking", metric="marking_interval",
            label="Rolled-in marking repeat distance", limit="max", value=3, unit="m",
            original="marked on bar/wire during rolling or by any other permanent marking at interval not more "
                     "than 3 meter: brand name/trade mark, grade, six digit identification number",
            condition="BIS-certified bars", source=SPM, page=5, clause="Annex C, 3"),
        req(f"{gp}:marking_content", group="marking", metric="marking_content", label="What is marked on the bar",
            limit="text",
            original="Brand name/trade mark of the manufacturer; grade of bar/wire; six-digit identification number "
                     "(2-digit BIS branch ID + last 4 digits of the licence number)",
            condition="BIS-certified bars", source=SPM, page=5, clause="Annex C, 3"),
        req(f"{gp}:bundle_tag", group="marking", metric="bundle_tag", label="Tag on each bundle or coil",
            limit="text", original="For each bundle/coil of bars/wires a tag shall be attached indicating cast/lot "
                                   "number, grade and size", source=S2008, page=11, clause="13.2"),
        req(f"{gp}:test_certificate_content", group="marking", metric="test_certificate",
            label="What the maker's test certificate must state", limit="text",
            original="Place of manufacture, nominal diameter, grade, rolled-in marking, cast/heat number, date of "
                     "testing, mass of the tested lot, individual test results for all properties",
            source=S2008, page=11, clause="12.4"),
    ]
    return rows


def write(name, fields, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"{name}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    write("standards", ["id", "is_number", "part", "year", "title", "plain_name", "category", "kind", "status",
                        "summary", "source_id"], [{
        "id": STD, "is_number": "IS 1786", "part": "", "year": "2008",
        "title": "High strength deformed steel bars and wires for concrete reinforcement — Specification",
        "plain_name": "TMT bars / reinforcement steel (sariya)", "category": "steel", "kind": "product",
        "status": "current",
        "summary": "The Indian Standard for steel bars used inside concrete (TMT bars). It sets 11 strength grades "
                   "from Fe 415 to Fe 700, the chemistry, strength and stretch each grade must reach, bend and "
                   "rebend tests, standard sizes with their weight per metre and allowed weight variation, and how "
                   "bars must be marked. Amended four times; Amendment 3 (2017) added the S grades, Fe 650 and "
                   "Fe 700 and replaced the strength table.",
        "source_id": S2008}])

    write("grades", ["id", "standard_id", "code", "plain_description", "added_by", "status", "source_id", "page",
                     "clause"], [{
        "id": f"grade:IS-1786-2008:{g}", "standard_id": STD, "code": code(g), "plain_description": GRADE_TEXT[g],
        "added_by": "" if g in ORIGINAL_2008 else A3, "status": "current", "source_id": SA3, "page": "1",
        "clause": "1.1"} for g in GRADES])

    write("requirements", REQ_FIELDS, build_requirements())

    write("test_methods", ["id", "standard_id", "title", "plain_summary", "source_id", "page", "clause"], [
        {"id": TM_TENSILE, "standard_id": STD, "title": "Tensile test",
         "plain_summary": "A full-size piece of bar is pulled in a machine until it breaks. The machine records the "
                          "stress at which it starts to yield, the peak stress (tensile strength) and how much it "
                          "stretched. Done per IS 1608 (Part 1), on the bar's effective cross-section.",
         "source_id": S2008, "page": "9", "clause": "9.2"},
        {"id": TM_BEND, "standard_id": STD, "title": "Bend test",
         "plain_summary": "A cold piece of bar is bent fully back over a round pin (mandrel) of a set diameter "
                          "until its sides are parallel. It passes if no cracks are visible. Done per IS 1599.",
         "source_id": S2008, "page": "9", "clause": "9.3"},
        {"id": TM_REBEND, "standard_id": STD, "title": "Rebend test",
         "plain_summary": "The bar is bent to 135°, aged in boiling water for 30 minutes, cooled, then bent back to "
                          "157.5°. It passes if no cracks are visible. Checks the bar stays tough after bending.",
         "source_id": S2008, "page": "9", "clause": "9.4"},
        {"id": TM_CHEM, "standard_id": STD, "title": "Chemical analysis",
         "plain_summary": "Samples of the molten steel (ladle analysis) or the finished bar (product analysis) are "
                          "analysed for carbon, sulphur, phosphorus and other elements, per IS 228 or another "
                          "established method.",
         "source_id": SA3, "page": "1", "clause": "4.2"},
        {"id": TM_PULLOUT, "standard_id": STD, "title": "Pull-out (bond) test",
         "plain_summary": "A bar is cast into a concrete cube and pulled out; the force needed shows how well the "
                          "ribs grip concrete compared with a plain bar. Done per IS 2770 (Part 1).",
         "source_id": S2008, "page": "6", "clause": "5.7"},
        {"id": TM_MASS, "standard_id": STD, "title": "Mass per metre check",
         "plain_summary": "Bar samples at least 0.5 m long are weighed and measured; mass divided by length is "
                          "compared with the nominal mass per metre for that size.",
         "source_id": S2008, "page": "7", "clause": "7.2.3"},
    ])

    write("amendments", ["id", "standard_id", "number", "issued", "summary", "source_id"], [
        {"id": "amd:IS-1786-2008:A2", "standard_id": STD, "number": "2", "issued": "2013-07",
         "summary": "Editorial changes to Table 3 (TS/YS ratio heading and '≥ 1.25').", "source_id": SA2},
        {"id": A3, "standard_id": STD, "number": "3", "issued": "2017-03",
         "summary": "Adds Fe 415S, Fe 500S, Fe 650 and Fe 700; replaces the chemistry table (adds carbon "
                    "equivalent limits per grade), Table 3 (TS/YS ratios, maximum yield for S grades) and the bend "
                    "and rebend mandrel tables.", "source_id": SA3},
        {"id": A4, "standard_id": STD, "number": "4", "issued": "2019-07",
         "summary": "Updates referenced standards (IS 1608 Part 1, IS 1599:2012, IS 2062:2011, IS 9417:2018), "
                    "removes 'maximum/minimum' from mandrel table headings and rewrites the BIS marking clause "
                    "13.4 for the BIS Act 2016.", "source_id": SA4},
    ])

    write("regulations", ["id", "kind", "number", "title", "issued", "in_force_from", "summary", "source_id"], [
        {"id": "reg:SO-3716E-2024", "kind": "order", "number": "S.O. 3716(E)",
         "title": "Steel and Steel Products (Quality Control) Order, 2024", "issued": "2024-08-29",
         "in_force_from": "2024-08-30",
         "summary": "Makes BIS certification (ISI mark) compulsory for 151 steel products listed in Schedule 1. "
                    "Supersedes S.O. 574(E) of 5 Feb 2024.", "source_id": SQCO},
        {"id": "reg:SO-574E-2024", "kind": "order", "number": "S.O. 574(E)",
         "title": "Steel and Steel Products (Quality Control) Order, 2024 (superseded)", "issued": "2024-02-05",
         "in_force_from": "", "summary": "Earlier steel QCO with 145 entries; superseded by S.O. 3716(E).",
         "source_id": "src:SO-574E-2024-Steel-QCO"},
    ])

    write("regulation_items", ["id", "regulation_id", "serial", "standard_ref", "product", "hs_codes", "exclusions",
                               "in_force_from", "source_id", "page"], [
        {"id": "item:SO-3716E-2024:11", "regulation_id": "reg:SO-3716E-2024", "serial": "11", "standard_ref": STD,
         "product": "High strength deformed steel bars and wires for concrete reinforcement",
         "hs_codes": "72131090 72142090", "exclusions": "Bars and wires of sizes less than 8 mm",
         "in_force_from": "2024-08-30", "source_id": SQCO, "page": "34"},
    ])

    write("links", ["from_id", "rel", "to_id", "valid_from", "valid_until", "source_id", "clause", "note"], [
        {"from_id": STD, "rel": "COVERED_BY", "to_id": "item:SO-3716E-2024:11", "valid_from": "2024-08-30",
         "valid_until": "", "source_id": SQCO, "clause": "Schedule 1, Sl. 11",
         "note": "Not deferred by S.O. 5134(E) or S.O. 3300(E)"},
        {"from_id": "reg:SO-574E-2024", "rel": "SUPERSEDED_BY", "to_id": "reg:SO-3716E-2024",
         "valid_from": "2024-08-30", "valid_until": "", "source_id": SQCO, "clause": "Preamble", "note": ""},
    ])
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
