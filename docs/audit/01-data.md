# Audit 1: v2 dataset amount and quality

> Note (2026-12-12): `reference/friday-v2-snapshot/` was removed from the working tree. Restore with `git checkout 6a8555c -- reference/`.

_Subagent audit, 2026-12-10, read-only. Scripts: `experiments/scripts/audit*.py`, `a4.py`. Line numbers refer to `reference/friday-v2-snapshot/backend/data/*.json`._

Summary: the data is accurate where it could be checked. Its weak points are thin records, boilerplate-heavy chunks and loose IDs.

## 1. Counts (Low)
- Cement 60 standards + 4 regulations = 64. Steel 20 + 9 = 29. ISI 0 + 9 = 9. Total 102, as the README says.
- 22 of the 102 aren't standards: procedures, overviews, QCOs, acts and timelines. 8 are how-to guides with no `date`, `reference`, `issued_by` or `status` (e.g. "Cement testing and certification pathway", "ISI Mark usage rules").
- No record for IS 8112 or IS 12269; they are only mentioned in IS 269's text.

## 2. Schema consistency (Med)
- All 80 standards have `source_url`, `last_verified`, `summary` and `products`; all 22 regulations have a source and date. `IS 228` (steel, near line 2540) has no year.
- Empty fields across the 80 standards: params 48 (60%), tests 40, refs 41, regs 41. The 41 empty-regs records include all of IS 4031 and IS 3812-1, so they have no GOVERNED_BY link.
- Params (432):
  - 10 use `value_text` instead of `value` (all `kind:"range"`), so they can't be compared as numbers.
  - 16 have an empty unit (ratios such as TS/YS and lime saturation factor).
  - Units are mixed: MPa (112), kg/cm² (4, cement :3212), N/mm² (1), cm²/g (3) next to m²/kg (16).
- The `grade` field is overloaded (244 string values): it holds ages ("7 day", cement :2613), conditions ("C3A <= 5%", :1893) and sizes ("5 mm", steel :1642), and mixes single grades with grade groups ("33, 43 and 53").
- `age_days` is set on only 54 params.
- `status` is free text with 21 distinct values.

## 3. Content depth (High for retrieval)
- Text written into the records (excluding generated sections): median 577 characters, range 50–4,074.
- Thinnest records:
  - IS 11263 (50), IS 11262 (54), IS 10850 (62), IS 5512 (73), IS 10890 (74)
  - IS 5516 (75), IS 5536 (86), IS 14345 (88), IS 10086 (91), IS 10078 (93)
  - All have 0 params, 0 tests and 0 refs. IS 8910 is equally thin.
- 587 chunks: 4–13 per record (median 5), 162–1,435 characters each (median 412).
- **342/587 chunks (58%) are generated template text** (Regulatory status / Certification and licence / Marking and legal sale / Source and verification, data.py:30-46).
  - 1,538 cross-record pairs are at least 80% similar.
  - 158 chunks fall into 15 groups identical apart from the ID.
  - Thin records are about 90% template text.

## 4. Links between records (Med)
- No duplicate IDs. All 143 regs, 127 covers and 22 parents links resolve.
- refs: 17 of 72 point to IDs not in the dataset (16 distinct), e.g. IS 14650:2023 ×2, IS 8112:2013, IS 12269:2013, IS 13920, IS 808, IS 513-1. stores.py:92 creates empty placeholder nodes for them.
- tests: 21 of 154 don't match.
  - Some are absent standards: IS 1599 ×5, IS 1521 ×4, IS 1757-1, IS 2770-1, IS 6491, IS 1528-1.
  - Others are yearless IDs ("IS 4031 (Part 6)" vs "IS 4031 (Part 6):1988", "IS 3535", "IS 1608 (Part 1)").
- TestMethod nodes are never linked to the matching Standard nodes.

## 5. Spot-check of 8 limits: all match
- IS 269: OPC 53 at 27/37/53 MPa; OPC 33 at 16/22/33 with a 48 cap; OPC 43 at 23/33/43 with a 58 cap.
- IS 1786: Fe 500 YS 500 / TS 545 / elongation 12%; Fe 500D TS 565 / 16% / S+P ≤ 0.075; Fe 415 14.5%.
- IS 2062: E250 at 250/410/23%/CE 0.42; E350 at 350/490/CE 0.47.
- IS 1489-1: fly ash 15–35%. IS 455: slag 25–70%. IS 12330: SO3 ≤ 2.5. IS 3812-1: Blaine 320.
- **To verify (Med):** IS 16415 composite cement is recorded as 23/33/43 MPa, with Amendment-1 ranges of fly ash 10–25 and slag 25–40 (cement :2731). The auditor recalled 16/22/33 and 15–35 / 20–50.
- IS 2062 yield values ignore thickness bands (Low).
- **Old editions (Med):** IS 15895 (2011), IS 3812-1 (2003), IS 6006 (1983), IS 1161 (1998), IS 4923 (1997) and IS 277 (2003) carry the current edition's ID with an older edition's values.
- 37 records come from law.resource.org scans; 31 of 80 editions date from before 1990.
- `last_verified` holds only 3 distinct dates, which looks like a bulk stamp.

## 6. Coverage gaps (Med)
- Missing: IS 456, IS 383, IS 10262, IS 4926, IS 516, IS 1077/12894/2185, IS 800, IS 1343. Mentioned only in passing: IS 13920, IS 6003, IS 2090, IS 13620, IS 14650.
- IS 1599 and IS 1521 have no records but are cited 9 times.
- Missing schemes: CRS, Scheme-X, hallmarking (1 mention), licence-number verification.

## Recommendations
1. Turn the template sections into metadata, not chunks (removes ~340 near-duplicates). (High)
2. Use one canonical ID form; resolve yearless refs; link TestMethod nodes to their Standard; add the missing targets. (Med)
3. Tidy params: min/max numbers, an `age_days`/`condition` field, SI units, unit "ratio" where blank. (Med)
4. Fill in or merge the thinnest records. (Med)
5. Re-source the mismatched editions and the scanned-copy records; verify dates per record. (Med)
6. Verify IS 16415. (Med)
7. Fill the coverage gaps; fix the README wording ("80 standards + 22 regulations/guides"). (Med/Low)
