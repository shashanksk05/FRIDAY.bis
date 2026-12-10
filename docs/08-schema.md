# CSV schema proposal (O-3), worked on IS 1786

_Session 2, 2026-12-11. **Shape approved** (D-56…D-59); column details are confirmed with the first extracted standard. It follows D-06 (one CSV per entity plus `links.csv`), D-13 (each limit a node), D-46…D-54 and D-55. The open choices are listed in §4._

All CSVs live in `data/csv/`. IDs follow D-53. Every fact row carries `source_id`, `page` and `clause`, so each answer can be traced to a page.

## 1. Tables

| File | One row per | Hand-made or generated |
|---|---|---|
| `sources.csv` | source PDF (`src:<file stem>`) | generated from `data/raw/manifest.csv` |
| `standards.csv` | standard edition (product spec or test method) | hand (Claude, D-49) |
| `grades.csv` | grade of a standard (D-46) | hand |
| `requirements.csv` | single limit or key fact (D-13, D-47, D-48) | hand |
| `test_methods.csv` | test procedure, as a plain summary (D-54) | hand |
| `amendments.csv` | amendment to a standard (D-48) | hand |
| `regulations.csv` | Act, Rules, Regulations, Order, amending Order | hand |
| `regulation_items.csv` | QCO Schedule entry (D-51) | hand |
| `provisions.csv` | consumer-facing legal rule (fee, compensation, exemption…) (D-56) | hand |
| `districts.csv` | hallmarking district (D-52) | hand |
| `links.csv` | relationship (D-10) | hand + derived in preprocess |
| `parts.csv` | searchable part (D-11, D-54) | generated in step 7 |

## 2. Columns

**sources**: `id, file, title, kind, publisher, issued, sha256, pages`

**standards**: `id, is_number, part, year, title, plain_name, category, kind (product|test_method), status (current|superseded), summary, source_id`

**grades**: `id, standard_id, code, plain_description, added_by, status, source_id, page, clause`

**requirements** (the core table)

| Column | Meaning |
|---|---|
| `id` | `req:<standard>:<grade or -general>:<metric>[_<qualifier>]` |
| `standard_id`, `grade_id` | grade blank when the limit applies to every grade |
| `group` | chemical · mechanical · physical · dimensional · marking · sampling · test_condition |
| `metric`, `metric_label` | canonical key (`yield_stress`) + plain label ("Yield strength") |
| `limit_type` | min · max · range · exact · text |
| `value`, `value_max`, `unit` | canonical numbers and unit (MPa, %, kg/m, ratio, ×d) |
| `original_text` | the source wording, units as written (D-53) |
| `condition` | when it applies, in words (D-47) |
| `size_min_mm`, `size_max_mm`, `age_h` | the same condition as exact numbers, when it is a bar size or a test age (D-57); blank otherwise |
| `formula` | formula as text; fact-check skips these rows (D-47) |
| `amended_by`, `history` | current value's amendment, and the earlier value(s) with where they came from (D-48) |
| `test_method_id` | how it's tested |
| `source_id`, `page`, `clause`, `table` | citation |
| `review` | blank · flagged · checked (D-50) |

**test_methods**: `id, standard_id, title, plain_summary, source_id, page, clause`

**amendments**: `id, standard_id, number, issued, summary, source_id`

**regulations**: `id, kind, number, title, issued, in_force_from, summary, source_id`

**regulation_items**: `id, regulation_id, serial, standard_ref, product, exclusions, in_force_from, source_id, page`

**provisions**: `id, regulation_id, topic, plain_rule, value, unit, condition, clause, source_id, page, confidence (law|guidance)`

**districts**: `id, state_code, state, district, regulation_id, source_id, page`

**links**: `from_id, rel, to_id, valid_from, valid_until, source_id, clause, note`

**parts**: `id, record_id, kind (summary|requirement|clause), text`

## 3. Worked example: IS 1786:2008 (TMT bars), as amended by A2–A4

Two sources feed most rows: the 2008 text (`src:IS-1786-2008`) and A3 (`src:IS-1786-2008-A3`), which replaces the chemistry table, Table 3 and Table 4 outright.

**standards.csv**
```
id,is_number,part,year,title,plain_name,category,kind,status,summary,source_id
std:IS-1786-2008,IS 1786,,2008,High strength deformed steel bars and wires for concrete reinforcement — Specification,TMT bars / reinforcement steel (sariya),steel,product,current,"Sets the grades (Fe 415 to Fe 700), chemistry, strength, ductility, bend tests, sizes, mass tolerances and marking for steel bars used in concrete.",src:IS-1786-2008
```

**grades.csv** (11 grades after A3; two of them shown)
```
id,standard_id,code,plain_description,added_by,status,source_id,page,clause
grade:IS-1786-2008:Fe500D,std:IS-1786-2008,Fe 500D,"Yield strength at least 500 MPa, with extra stretch before breaking (D = ductile); common for houses.",,current,src:IS-1786-2008,3,1.1
grade:IS-1786-2008:Fe500S,std:IS-1786-2008,Fe 500S,"Yield strength 500–650 MPa with the highest ductility; meant for earthquake-prone and special structures.",amd:IS-1786-2008:A3,current,src:IS-1786-2008-A3,1,1.1
```

**requirements.csv** (selected rows; IS 1786 will have about 200)
```
id,standard_id,grade_id,group,metric,metric_label,limit_type,value,value_max,unit,original_text,condition,size_min_mm,size_max_mm,age_h,formula,amended_by,history,test_method_id,source_id,page,clause,table,review
req:IS-1786-2008:Fe500D:yield_stress_min,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,mechanical,yield_stress,Yield strength,min,500,,MPa,"0.2 percent proof stress/yield stress, Min, N/mm2: 500.0",,,,,,amd:IS-1786-2008:A3,,tm:IS-1786-2008:tensile,src:IS-1786-2008-A3,2,8.1,Table 3,
req:IS-1786-2008:Fe500S:yield_stress_max,std:IS-1786-2008,grade:IS-1786-2008:Fe500S,mechanical,yield_stress,Yield strength,max,650,,MPa,"0.2 percent proof stress/yield stress, Max, N/mm2: 650.0",,,,,,amd:IS-1786-2008:A3,,tm:IS-1786-2008:tensile,src:IS-1786-2008-A3,2,8.1,Table 3,
req:IS-1786-2008:Fe500D:ts_ys_ratio_min,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,mechanical,ts_ys_ratio,Tensile-to-yield ratio,min,1.10,,ratio,TS/YS ratio ≥ 1.10 (but TS not less than 565 N/mm2),,,,,,amd:IS-1786-2008:A3,"Before A3: TS at least 10 percent more than actual yield stress, not less than 565 N/mm2 (2008, Table 3)",tm:IS-1786-2008:tensile,src:IS-1786-2008-A3,2,8.1,Table 3,
req:IS-1786-2008:Fe500D:tensile_strength_min,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,mechanical,tensile_strength,Tensile strength,min,565,,MPa,but TS not less than 565 N/mm2,,,,,,amd:IS-1786-2008:A3,,tm:IS-1786-2008:tensile,src:IS-1786-2008-A3,2,8.1,Table 3,
req:IS-1786-2008:Fe500D:elongation_min,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,mechanical,elongation,Elongation at break,min,16.0,,%,"Elongation, percent, Min, on gauge length 5.65√A: 16.0",,,,,,amd:IS-1786-2008:A3,,tm:IS-1786-2008:tensile,src:IS-1786-2008-A3,2,8.1,Table 3,
req:IS-1786-2008:Fe500D:uniform_elongation_min,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,mechanical,uniform_elongation,Total elongation at maximum force,min,5,,%,"Total elongation at maximum force, percent, minimum: 5",Tested only when the buyer asks for it,,,,,amd:IS-1786-2008:A3,,tm:IS-1786-2008:tensile,src:IS-1786-2008-A3,2,8.1,Table 3,
req:IS-1786-2008:Fe500D:carbon_max,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,chemical,carbon,Carbon,max,0.25,,%,"Carbon, percent, maximum: 0.25",Ladle analysis,,,,,amd:IS-1786-2008:A3,,,src:IS-1786-2008-A3,1,4.2,,
req:IS-1786-2008:Fe500D:carbon_equivalent_max,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,chemical,carbon_equivalent,Carbon equivalent (weldability),max,0.50,,%,Carbon equivalent: 0.50,,,,,CE = C + Mn/6 + (Cr + Mo + V)/5 + (Ni + Cu)/15,amd:IS-1786-2008:A3,"Before A3: 0.53 with microalloys, 0.42 without (all grades, 2008 cl. 4.2 Note 1)",,src:IS-1786-2008-A3,1,4.2,,
req:IS-1786-2008:Fe415D:carbon_max,std:IS-1786-2008,grade:IS-1786-2008:Fe415D,chemical,carbon,Carbon,max,0.30,,%,"Carbon, percent, maximum: 0.30",Ladle analysis,,,,,amd:IS-1786-2008:A3,"Before A3: 0.25 (2008, cl. 4.2)",,src:IS-1786-2008-A3,1,4.2,,flagged
req:IS-1786-2008:Fe500D:bend_mandrel_upto20,std:IS-1786-2008,grade:IS-1786-2008:Fe500D,mechanical,bend_mandrel_diameter,Bend test mandrel diameter,exact,3,,×d,Up to and including 20 mm: 3ɸ,Bar size up to and including 20 mm,,20,,,amd:IS-1786-2008:A3,,tm:IS-1786-2008:bend,src:IS-1786-2008-A3,2,9.3,Table 4,
req:IS-1786-2008:-general:nominal_mass_12mm,std:IS-1786-2008,,dimensional,nominal_mass,Nominal mass per metre,exact,0.888,,kg/m,12 mm: 0.888 kg,Bar size 12 mm,12,12,,,,,,src:IS-1786-2008,7,6.2,Table 1,
req:IS-1786-2008:-general:mass_tolerance_batch_upto10,std:IS-1786-2008,,dimensional,mass_tolerance_batch,Mass tolerance (batch),range,-7,7,%,Up to and including 10: ±7,Bar size up to and including 10 mm,,10,,,,,,src:IS-1786-2008,7,7.2.2,Table 2,
req:IS-1786-2008:-general:marking_interval_max,std:IS-1786-2008,,marking,marking_interval,Rolled-in marking repeat distance,max,3,,m,"brand, grade and a six-digit ID … every 3 m or less",,,,,,,,,src:BIS-PM-IS-1786-Rev4-2020,…,…,,
```
The Fe 415D carbon row is flagged because A3 raised it from 0.25 to 0.30 while every other D grade stayed at 0.25. It may be a BIS misprint; the row keeps what the source says until the owner reviews it. The Table 1 mass reads "0.88S" in the OCR'd scan; 0.888 is correct (π/4 × 12² × 0.00785) and is checked by eye (D-41).

**test_methods.csv**
```
id,standard_id,title,plain_summary,source_id,page,clause
tm:IS-1786-2008:tensile,std:IS-1786-2008,Tensile test,"A full-size bar piece is pulled until it breaks; the machine records when it starts to yield, the peak load and how much it stretched. Done per IS 1608 (Part 1).",src:IS-1786-2008,9,9.2
tm:IS-1786-2008:bend,std:IS-1786-2008,Bend test,"A cold bar piece is bent fully back over a round mandrel; it passes if no cracks are visible.",src:IS-1786-2008,9,9.3
```

**amendments.csv**
```
id,standard_id,number,issued,summary,source_id
amd:IS-1786-2008:A3,std:IS-1786-2008,3,2017-03,"Adds Fe 415S, Fe 500S, Fe 650 and Fe 700; replaces the chemistry table, Table 3 (TS/YS ratios, max yield for S grades) and Table 4.",src:IS-1786-2008-A3
```

**regulation_items.csv**
```
id,regulation_id,serial,standard_ref,product,exclusions,in_force_from,source_id,page
item:SO-3716E-2024:11,reg:SO-3716E-2024,11,std:IS-1786-2008,High strength deformed steel bars and wires for concrete reinforcement,Bars below 8 mm,…,src:SO-3716E-2024-Steel-QCO,…
```

**links.csv**
```
from_id,rel,to_id,valid_from,valid_until,source_id,clause,note
std:IS-1786-2008,HAS_GRADE,grade:IS-1786-2008:Fe500D,,,src:IS-1786-2008,1.1,
grade:IS-1786-2008:Fe500D,HAS_REQUIREMENT,req:IS-1786-2008:Fe500D:yield_stress_min,,,,,
req:IS-1786-2008:Fe500D:yield_stress_min,TESTED_BY,tm:IS-1786-2008:tensile,,,,,
amd:IS-1786-2008:A3,AMENDS,std:IS-1786-2008,2017-03-01,,src:IS-1786-2008-A3,,
std:IS-1786-2008,COVERED_BY,item:SO-3716E-2024:11,,,src:SO-3716E-2024-Steel-QCO,,
item:SO-3716E-2024:11,ITEM_OF,reg:SO-3716E-2024,,,,,
reg:SO-574E-2024,SUPERSEDED_BY,reg:SO-3716E-2024,2024-08-29,,src:SO-3716E-2024-Steel-QCO,,
reg:SO-5134E-2025,DEFERS,item:SO-3716E-2024:23,2025-11-20,2028-11-20,src:SO-5134E-2025-Steel-QCO-Amendment,,3-year deferral
```
Derived in preprocess (D-10), not hand-typed: `PART_OF`, `CITES` (every row to its `source_id`), and `HAS_REQUIREMENT` from `grade_id` / `standard_id`.

## 3b. Adjustments from the first full extraction (IS 1786, 2026-12-11)

- **One folder per standard:** `data/csv/<standard>/<table>.csv`. The loader concatenates folders, so each standard can be reviewed and diffed on its own; still one CSV per entity (D-06).
- **Transcription script:** `data/transcribe/<standard>.py` holds the source tables typed once, as printed, and expands them into rows. Re-run it if columns change.
- **`requirements.review_note`** added: why a row is flagged, or how it was checked (e.g. "checked on the page image").
- **`regulation_items.hs_codes`** added (D-51 lists HS codes).
- **`links.csv` holds only links no column already implies.** Preprocess derives `HAS_GRADE`, `HAS_REQUIREMENT`, `TESTED_BY`, `AMENDS`, `ITEM_OF`, `CITES` and `PART_OF` from the reference columns, so they can't be typed twice or disagree. Hand-written: `COVERED_BY`, `SUPERSEDED_BY`, `DEFERS`.
- **Pages** are PDF page numbers of the file in `data/raw` (same as `data/extracted`), not the printed page numbers.

## 3c. Additions from the law step (2026-12-11)

- **`regulations`** gains `published` (deferral periods run from Gazette publication, which can differ from the order date). `kind`: act · rules · regulations · order · amendment_order · amendment_regulations · guidance.
- **`regulation_items`** gains `is_number`, `in_force_text` (the source wording, e.g. "6 months from the date of notification"), `review` and `review_note`; `standard_ref` is filled only for standards we hold. `COVERED_BY` (standard → item) is derived from `standard_ref`; links.csv adds only extra cases (e.g. IS 1489 Part 2 under the cement QCO).
- **`provisions`** gains `original_text`, `amended_by`, `history`, `review` and `review_note`; `confidence` is `law` or `guidance` (D-55).
- **New link types:** `AMENDS` (amendment regulations/orders → principal), `REQUIRES_STANDARD` (Hallmarking Order → IS 1417).
- **Districts** (`districts.csv`: id, state_code, state, district, regulation_id, source_id, page, review_note) wait for D-61.

## 4. Choices made (session 2)

- D-56: legal rules go in a separate `provisions` table.
- D-57: size and age conditions are stored as words plus `size_min_mm`, `size_max_mm` and `age_h` columns.
- D-58: per-size tables keep every cell as its own row.
- D-59: deferral dates go on the `DEFERS` link (`valid_from`, `valid_until`).
