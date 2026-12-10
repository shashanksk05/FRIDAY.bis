# Dataset plan: inventory, gaps and steps

_Session 2, 2026-12-10. Built from the owner's first upload (49 files). Decisions: D-41…D-54 in `docs/01-decisions.md`._

## 1. Inventory of the first upload

Text check done with `pypdf` (pages, extractable characters, title line).

| Area | Files | Text | Notes |
|---|---|---|---|
| Cement specs | IS 269:2015 + A1 (2023); IS 455:2015 + A1 (2018), A2 (2023); IS 1489 (Part 1):2015 + A1; IS 1489 (Part 2):2015; IS 8042:2015 + A1 (2023); IS 12330:1988; IS 16415:2015 + A1 (2023); IS 18189:2023 | **IS 269, 455, 16415: none. IS 1489-2: 7 of 13 pages.** Others fine | Broken font encoding → D-41 (compendium + visual check). Duplicate file `8042a1 (1).pdf` dropped |
| Cement tests | IS 4031 Parts 3 (+A1, A2), 4 (+A2), 5 (+A1, A2), 6 | Fine (old scans, some OCR noise) | Part 4 Amendment 1 not in the upload |
| Cement overview | BIS Compendium of Cement Standards (May 2025), 47 pages | Fine | Main source for D-41 |
| Steel specs | IS 1786:2008; IS 1786 Product Manual Rev 2 (2019); IS 2062:2011; **IS 2062 (Part 1):2025**; **IS 432 (Part 1):2026** | IS 1786 is a scan with OCR noise | IS 1786 amendments 1–3 missing (the S grades come from A1). New editions → D-42 |
| Steel law | Steel QCO S.O. 574(E), 5 Feb 2024 (145 standards); Amendment S.O. 3300(E), 20 Jun 2026 | Fine | See gap 3 |
| Gold spec | IS 1417:2016 + A1 (2021), A2 (Jul 2025, 9K), A3 (Aug 2026) | Fine | |
| Gold law | Fourth Amendment S.O. 5997(E), 2 Nov 2026 (district list); HUID circular (Jun 2021) | Fine | Principal order missing (gap 2) |
| Gold, consumer | Testing of old gold at BIS centres | Fine | In scope (D-43) |
| Gold, out of scope | AHC guidelines (Jun 2026), AHC quality manual, refinery/mint guidelines, GMS/CPTC policies and lists, refinery list, coin/bullion STI, jeweller registration steps, EOI | — | Not used (D-43). Kept in `data/raw/_out_of_scope/` for reference |

## 2. Facts the upload settled

- IS 1417 now has 3 amendments: A2 (July 2025) adds 9K; A3 (August 2026) changes clause 3.9.
- IS 16415 A1 (2023) changed composite cement proportions: clinker ≥45% (or OPC ≥50%), fly ash 10–25%, slag 25–40%.
- The IS 1786 product manual lists Fe 650 and Fe 700 grades and the bar-marking rule: brand, grade and a six-digit ID at most every 3 m.
- Steel QCO 2024: IS 1786 is compulsory **except bars below 8 mm**; IS 2062 except bars/rods below 6 mm and sections below 50×50×6 mm.
- Steel QCO amendment S.O. 3300(E), 20 Jun 2026: Schedule 1 serials 23 and 129 deferred 3 years; serials 51–53 deferred to 31 Mar 2027.
- Gold Fourth Amendment: mandatory hallmarking districts list replaced; the previous amendment was S.O. 4345(E), 3 Aug 2026.

## 3. Gaps (owner to add, D-44 / D-45)

Second upload (same day) closed most gaps:

| # | Gap | Status |
|---|---|---|
| 1 | Cement QCO 2003, S.O. 191(E) | **Received.** A 4-page scan with no text layer; short enough to transcribe and check by eye. No amendments supplied |
| 2 | Hallmarking Order 2020, S.O. 205(E) | **Received** (third upload). In force 15 Jan 2021; seven exemptions in cl. 2(3): export, under 2 g, in transit to an Indian AHC, medical/dental/veterinary/scientific/industrial use, gold thread, unfinished articles, bullion |
| 3 | Steel QCO S.O. 3716(E), 29 Aug 2024 | **Received.** It supersedes S.O. 574(E) and has **151** Schedule 1 entries, not 145 (adds IS 18316, 18384, 18385, 18513, 1469, 1466). The 2026 amendment's deferrals hit serials 23 (IS 2879), 129 (IS 5518) and 51–53 (stainless utensil sheet) only; IS 1786 (11), IS 2062 (17) and IS 432-1 (18) stay in force |
| 4 | Steel QCO amendment S.O. 5134(E), 20 Nov 2025 | **Received** (third upload). Defers 42 serials for 3 years (to 20 Nov 2028) and 13 serials for 1 year (lapsed 20 Nov 2026, so back in force). **IS 1786 (11), IS 2062 (17) and IS 432-1 (18) are not deferred**; the secondary sources were wrong. Deferrals need from/until dates in the data so answers are date-correct |
| 5 | IS 1786 amendments | **A2 (2013), A3 (2017), A4 (2019) received; A1 still missing.** A3 replaces clause 1.1, the chemistry table and Tables 3 and 4 outright (adds Fe 415S/500S/650/700, TS/YS ratios, max yield for S grades), so most of A1 is superseded. A new IS 1786 copy (reaffirmed 2013/2018 reprint) replaces the first one. Product Manual **Rev 4 (Jul 2020)** received in the third upload; it replaces Rev 2 (counts 4 amendments, sizes to 50 mm, same 3 m marking rule) |
| 6 | BIS Act, 2016 | **Received** (17 pages, clean text) |
| 7 | IS 4031 (Part 4) Amendment 1 | Optional, still missing |
| 8 | Web pages printed to PDF (D-45) | **Replaced by official PDFs (D-55)**, fourth upload: BIS Rules 2018 (Rule 49 compensation: 2× the purity shortfall plus testing charges), Hallmarking Regulation amendments 2021 (alteration up to 50% of weight or 2 g, whichever is lower), 2022 and 2026 (fee Rs 75 per article, minimum Rs 200), Brief on Hallmarking (Oct 2026) |
| 9 | Principal BIS (Hallmarking) Regulations 2018 | Missing; only its amendments are in. Optional, since the amendments carry the consumer-facing rules |
| 10 | BIS Care app page | Missing; optional (⌘P → Save as PDF from bis.gov.in) |

Steel QCO entries are 151 (D-51 said 145, from the superseded order).

Other points from the fourth upload:
- IS 1417 has 8 grades: **24KF (999) is for bullion and coins only**; jewellery uses 7 (24KS 995, 23K 958, 22K 916, 20K 833, 18K 750, 14K 585, 9K 375).
- The Brief says 392 districts; the Gazette S.O. 5997(E) says 398. **Use the Gazette.**
- The Brief lists a Kundan/Polki/Jadau exemption that is not in the 2020 Order: flag it, don't state it as law.
- Every BIS standard PDF carries a watermark with the downloader's name, email and IP; it is stripped at extraction (D-55).

The upload-to-record map is `data/sources.seed.csv` (tracked): upload name, clean name, category, record ID, kind, what it amends, use or skip.

## 4. Steps

Each step is checked with the owner before it starts.

1. **Intake.** Copy files to `data/raw/{cement,steel,gold,law,_out_of_scope}/` with clean names (`IS-269-2015.pdf`, `IS-269-2015-A1.pdf`, `SO-574E-2024.pdf`). Write `data/raw/manifest.csv`: file, sha256, document, edition, amendment of, official URL, date checked. `data/raw` is git-ignored; the manifest is not.
   **Done:** `python -m friday.preprocess intake --from <upload folder>`, driven by `data/sources.seed.csv`. 62 files copied (50 in use, 12 out of scope or superseded), 2 duplicates skipped, every upload matched.
2. **Text extraction.** Per-page text into `data/extracted/` (git-ignored), with a coverage report flagging unreadable or noisy pages. D-41 fallback for IS 269/455/16415/1489-2; the same visual check for the IS 1786 scan.
   **Done:** `python -m friday.preprocess extract` (`page <file> <n>` prints one page). 50 files, 521 pages: 463 ok, 44 decoded, 1 noisy, 13 empty. Watermark stripped on every page that had one; a scan of the output found no personal data (the remaining email/IP-shaped strings are `bis.gov.in` addresses and clause numbers like 7.2.3.1).
   **Finding:** the "unreadable" cement PDFs (IS 269, 455, 16415, most of 1489-2) are not broken. Their glyphs are named `/G<hex>` with the ASCII code, so decoding recovers the full text, tables included. This weakens the premise of D-41 (owner to confirm). Still unreadable: S.O. 191(E) (4-page scan, no text layer). The IS 1786 scan reads but has OCR noise (e.g. "‘Ihbk 2" for "Table 2"), so its numbers still need the visual check.
3. **Gap check.** Re-run the inventory when the gap files arrive; close gaps 1–7.
4. **Schema (O-3).** Propose exact columns with IS 1786 as the worked example (a grade-heavy standard), then confirm. Tables, following D-06 and D-46…D-54: `standards`, `grades`, `requirements`, `test_methods`, `amendments`, `regulations`, `regulation_items` (the 145 QCO entries), `districts`, `sources`, `links`, `parts`.
5. **Extraction (D-49).** Standard by standard: every row of the requirement tables, page and clause cited, amendments applied with history (D-48), conditions and formulas per D-47, canonical units plus source wording (D-53).
   **IS 1786 done (2026-12-11):** `data/csv/IS-1786-2008/`: 11 grades, 209 requirements, 6 test methods, 3 amendments, the QCO entry and links. Scan values checked on page images; A3 chemistry checked on the rendered page.
   **Cement done (2026-12-11):** `data/transcribe/cement.py` → IS 269, 455, 1489-1, 1489-2, 8042, 12330, 16415, 18189 and test methods IS 4031 Parts 3–6 (plus light rows for Parts 2, 8, 10 and IS 4032 in `cement-test-references`). 378 requirement rows; amendments applied with history (IS 269 A1, IS 455 A1–A2, IS 1489-1 A1, IS 8042 A1, IS 16415 A1, IS 4031 A1–A3). Owner decision: IS 1786 Fe 415D carbon stays 0.30 as published.
   Cross-check: 0 structural errors; every compared number also appears in the compendium except one compendium misprint (IS 12330 sulphate expansion: standard 0.045%, compendium 0.45%). Flagged for review: IS 269 sleeper C3A wording ("10.0 / 9.0"), IS 12330 scan values (checked on page images).
   **Gold done (2026-12-11):** `data/transcribe/gold.py` → IS 1417 with A1–A3: 8 grades (24KF bullion/coins only, 24KS, 23K, 22K, 20K, 18K, 14K, 9K), 26 rows: fineness and karat per grade, no shortfall on first test, at most 2 ppt on re-test of hallmarked jewellery, hallmark content (BIS mark + grade/fineness + unique ID), the coin definition (24KF only, A3) and the cadmium-free rule (in abeyance per A1). A3 deleted the clause allowing articles under 2 g to be hallmarked; the under-2 g exemption now comes only from the Hallmarking Order (law step).
   **IS 2062 and IS 432 done (2026-12-11):** `data/transcribe/steel.py`.
   - IS 2062 (Part 1):2025: 11 grades E 235–E 650 (quality A/BR/B0/C in `condition`), 283 rows: ladle chemistry and carbon equivalent per quality group (merged table cells checked on the rendered page), tensile strength, yield and elongation by thickness band, bend diameter, Charpy impact per quality, product-analysis variation, micro-alloy/copper/nitrogen limits, sampling, marking.
   - IS 2062:2011: superseded, kept as a light record linked `SUPERSEDED_BY` the 2025 edition (D-42); tables not transcribed.
   - IS 432 (Part 1):2026: mild steel Grade I/II and medium tensile bars, 23 rows (strength by size band, elongation, chemistry by reference to IS 2062 E 250/E 410, sizes, marking).
   - Steel QCO serials 17 and 18 now point to the new editions (QCO clause 7: revisions apply from publication).
   **Law done (2026-12-11), except districts:**
   - `steel_qco.py` → `steel-qco/`: S.O. 3716(E) with all 151 Schedule 1 entries (IS number, product, exclusions, HS codes, start date; parsed from the text, every entry verified on its page), S.O. 574(E) superseded, and 60 `DEFERS` links (S.O. 5134(E): 42 entries to 20 Nov 2028, 13 to 20 Nov 2026 (lapsed); S.O. 3300(E): serials 23 and 129 to 22 Jun 2029, 51–53 to 31 Mar 2027). IS 1786 (serial 11), IS 2062 (17) and IS 432-1 (18) are not deferred. The IS 1786 folder no longer duplicates QCO rows.
   - `law.py` → `bis-act-rules/` (33 provisions: standards voluntary unless mandated, compulsory certification, seller duties, recalls, penalties under s. 29, who can complain, compounding, appeals, Rule 49 compensation) and `hallmarking/` (29 provisions: Hallmarking Order 2020 and its 7 exemptions, enforcement, lifetime registration, the alteration rule (50% or 2 g), 2026 fees, HUID, BIS Care verification, shop display and invoice rules, old-gold testing). Guidance rows carry `confidence = guidance`; the Kundan/Polki/Jadau exemption (Brief only) and the undated ₹45 old-gold testing fee are flagged.
   - `cement_qco.py` → `cement-qco/`: S.O. 191(E) (2003) transcribed from page images; 12 named varieties linked to the standards we hold; every row flagged as possibly outdated (D-62). Composite, sulphate resisting and calcined clay limestone cement are not named in the 2003 text.
   - **Pending:** hallmarking districts (D-52, D-61), waiting for the owner's download of the earlier amendment orders.
6. **Cross-check and review (D-50).** `python -m friday.preprocess check <folder>` validates structure and looks for every number on its cited page; it writes `data/review/<folder>.md`. IS 1786: 0 structural errors, 200/209 numbers found on the cited page; 5 misses are OCR garble, plus 3 rows Claude flagged. Review sheet: flagged rows + a 10% sample. The number check is weak for small integers (e.g. a mandrel factor of 3 is "found" almost anywhere); the owner's sample review covers that.
   Original plan: A script checks that every number appears in the source text or the compendium; flagged rows plus a 10% sample go into a review sheet for the owner.
7. **Parts and links (D-10, D-54).** Generated summary, one sentence per requirement, one part per clause; explicit links: grade → requirement, requirement → test method, standard → amendment, standard → QCO, old edition → new edition, district → hallmarking order.
   **Done (2026-12-11):** `python -m friday.preprocess parts` builds `data/build/parts.jsonl` (git-ignored, D-65); `--show <record id>` prints one record's parts. 1,824 parts for 266 records: 17 standard summaries, 919 requirement sentences (D-64 template), 639 clause parts from the extracted text of current standards and their amendments (committee pages skipped; median ~440 characters, cap ~1,500), 16 regulation summaries, 70 provisions (guidance marked) and 163 QCO entries (with deferral dates). `check_parts` rejects duplicate ids, empty parts, unknown records and records without a summary part; 0 errors.
8. **Validate and load.** `friday.preprocess` (validation, derived links) and `friday.loader` (wipe and reload Neo4j).
   **Loader built (2026-12-11):** `python -m friday.loader plan` (no database: validates all folders together, derives links, counts), `load` (refuses if the plan has any error; wipes Neo4j, creates unique-id constraints, writes nodes and relationships in batches) and `verify` (compares Neo4j with the plan). Current plan: 3,149 nodes (Standard 17, Grade 38, Requirement 919, TestMethod 20, Amendment 20, Regulation 16, RegulationItem 163, Provision 70, Source 62, Part 1,824) and 6,251 relationships, 0 errors. Derived relationships: HAS_GRADE, ADDS_GRADE, HAS_REQUIREMENT, BELONGS_TO, TESTED_BY, AMENDED_BY, HAS_TEST_METHOD, AMENDS, ITEM_OF, COVERED_BY, HAS_PROVISION, LISTED_IN, CITES, PART_OF; hand-written: SUPERSEDED_BY, DEFERS, REQUIRES_STANDARD, extra COVERED_BY/AMENDS. **Loaded 2026-12-11:** `load` then `verify`: 3,149 nodes, 6,251 relationships, 0 differences; sample queries (Fe 500D yield, IS 1786 QCO status, 47 entries deferred today) return the expected answers. Vectors on Part nodes come after the embedding choice (O-8).
9. **Golden set (D-21).** About 50 questions, including gold and district questions.
   **Draft 1 (2026-12-11):** `eval/golden.json`, 57 questions (steel 18, cement 17, gold 15, law 3, guards 4) with intent, expected records (`all`/`any`), key facts and must-not answers; one follow-up (D-19). `python -m friday.eval check` proves every key is grounded (expected records exist; every number in a key fact is in those records; wordy facts warn if unrelated): 0 errors, 0 warnings. It also writes the owner's review sheet `eval/golden-review.md`. Intents are a draft list for the intent layer (D-14). The runner that scores the pipeline comes with the pipeline.
