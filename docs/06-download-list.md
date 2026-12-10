# Download list (draft for the owner to confirm, O-2)

_Drafted 2026-12-10, session 2. Status: **scope confirmed** (D-35…D-37). Entries marked ~~struck~~ were dropped by those decisions; they stay listed so the reasoning is visible._

This list covers what to download for each category: cement, steel, gold, plus the shared ISI/BIS-law material. Only official sources are allowed (D-04), and the owner downloads everything (D-05).

## How to download

- **Indian Standard PDFs** are free after registering on the BIS standards portal. The steps are in BIS's guide: <https://www.bis.gov.in/wp-content/uploads/2021/10/STEPS-TO-DOWNLOAD-INDIAN-STANDARDS.pdf>. Search each IS number there and download the **current edition with all amendments**. Amendments are separate PDFs, so download them too.
- **Status check:** for each standard, note the edition year and the "reaffirmed/reviewed" year shown on its BIS details page. These go in `sources.csv` with the date you checked (D-04).
- **Orders and notifications:** download the Gazette PDF (egazette.gov.in) by its S.O. number, or the copy BIS links from its pages.
- File naming: `IS-269-2015.pdf`, `IS-269-2015-A1.pdf`, `SO-191E-2003-cement-QCO.pdf`. Put them in a folder per category.

Priority: **P1** = needed for the core consumer questions; **P2** = useful, include if time allows.

## 1. Cement

| # | Document | What a consumer gets from it | P | v2 had? |
|---|---|---|---|---|
| C1 | IS 269:2015 Ordinary Portland Cement (33/43/53, 43S/53S) + amendments | Grades and their strengths, setting time, what the bag must show. It replaced IS 8112 (43) and IS 12269 (53), so **those are not needed** | P1 | yes |
| C2 | IS 1489 (Part 1):2015 PPC, fly ash based + amendments | The most common bag cement; fly-ash limits, strength | P1 | yes |
| C3 | IS 1489 (Part 2):2015 PPC, calcined clay based | Second PPC type | P2 | yes |
| C4 | IS 455:2015 Portland Slag Cement + amendments | Slag limits, when PSC is used | P1 | yes |
| C5 | IS 16415:2015 Composite Cement | Newer blended cement sold retail | P1 | yes |
| C6 | IS 8042:2015 White Portland Cement + Amendment 1 | White cement for finishing work; whiteness | P1 | yes |
| C7 | IS 12330 Sulphate Resisting Portland Cement | Foundations in salty or sulphate soil | P2 | yes |
| C8 | IS 18189:2023 LC3 (limestone calcined clay) cement | New low-carbon cement consumers may see | P2 | yes |
| C9 | IS 4031 (Part 3) Soundness, (Part 4) Consistency, (Part 5) Setting time, (Part 6) Compressive strength | Explains what "28-day strength" and "setting time" mean and how they're tested. The 4 parts the v2 eval set uses | P1 | yes |
| ~~C10~~ | ~~IS 4031 (Part 2) Fineness (Blaine)~~ | Dropped (D-35) | — | yes |
| C11 | Cement (Quality Control) Order, 2003, S.O. 191(E), 17 Feb 2003, plus any amendments | Makes the ISI mark mandatory for cement: the "can it be sold without ISI?" answer | P1 | yes |
| C12 | BIS Compendium of Cement Standards (May 2025): <https://www.bis.gov.in/wp-content/uploads/2025/05/COMPENDIUM-OF-CEMENT-STANDARDS.pdf> | One official PDF summarising the cement standards; use it to check editions | P1 | partly |
| C13 | BIS Scheme-I compulsory certification list: <https://www.bis.gov.in/product-certification/products-under-compulsory-certification/scheme-i-mark-scheme/?lang=en> | Official list of which cements (and steels) are compulsory. Save the page as PDF | P1 | — |

v2 had about 60 cement records, including old specialty cements (IS 6452, 6909, 8043, 8229, 12600…) and lab-apparatus standards (IS 5512–5536, 10078…). Most of these are dropped as not consumer-relevant (D-03).

## 2. Steel

| # | Document | What a consumer gets from it | P | v2 had? |
|---|---|---|---|---|
| S1 | IS 1786:2008 High strength deformed bars (TMT) + Amendments 1–3 | Fe 415/500/550/600 and D/S grades: the "Fe 500 vs Fe 500D" answers. A fifth revision was in draft (June 2025); check on the portal whether it has been published | P1 | yes |
| S2 | BIS Product Manual for IS 1786 (Rev 2): <https://bis.gov.in/wp-content/uploads/2019/05/IS-1786-Product-Manual-Revision-2-.pdf> | What the bar's marking must show, and how BIS tests it | P1 | — |
| S3 | IS 432 (Part 1):1982 Mild steel and medium tensile bars | Older plain bars still sold | P2 | yes |
| S4 | IS 2062:2011 Hot-rolled structural steel (E250…) + amendments | Angles, channels, beams for sheds and gates | P1 | yes |
| ~~S5~~ | ~~IS 1608 (Part 1):2018 Tensile testing~~ | Dropped (D-35) | — | yes |
| ~~S6~~ | ~~IS 277:2018 Galvanised steel sheets~~ | Dropped for now (D-36) | — | yes |
| ~~S7~~ | ~~IS 1239 (Part 1):2004 Steel tubes/pipes~~ | Dropped for now (D-36) | — | yes |
| S8 | Steel and Steel Products (Quality Control) Order, 2024 + Schedule | Which steel products need the ISI mark | P1 | yes |
| S9 | Steel QCO Amendment Order, S.O. 5134(E), 20 Nov 2025 | Deferrals for IS 2062 / IS 1786 entries. Sources disagree on the length, so the Gazette text settles it | P1 | yes |
| S10 | Any 2026 Steel QCO amendment (v2 cited one) | Latest status | P1 | yes |

## 3. Gold (consumer hallmarking only, D-02)

| # | Document | What a consumer gets from it | P | v2 had? |
|---|---|---|---|---|
| G1 | IS 1417:2016 Gold and gold alloys, jewellery/artefacts: fineness and marking + all amendments (including the one adding **9K / 375**, July 2025) | The 8 purity grades: 24K999, 24K995, 23K958, 22K916, 20K833, 18K750, 14K585, 9K375. Answers "what does 22K mean?" | P1 | no |
| G2 | Hallmarking of Gold Jewellery and Gold Artefacts Order, 2020 | Makes hallmarking mandatory; exemptions (under 2 g, export, bullion) | P1 | no |
| G3 | Latest amendment: S.O. 5997(E), 2 Nov 2026 (Fourth Amendment, 398 districts) | Which districts are covered now. Earlier 2026 amendments only replaced the district list, so only the latest is needed | P1 | no |
| G4 | BIS Hallmarking FAQ: <https://www.bis.gov.in/hallmarking-overview/hallmarking-faqs/hallmarking-faq> (save as PDF) | The 3 marks (BIS logo, purity, HUID), how to verify | P1 | no |
| G5 | BIS Hallmarking consumer protection: <https://www.bis.gov.in/hallmarking-overview/consumer-protection/> | Compensation of **2× the purity shortfall** plus testing charges, and how to complain | P1 | no |
| G6 | HUID implementation circular (21 Jun 2021): <https://services.bis.gov.in/tmp/implemetationofHUID_tgWc_2021-06-21.pdf> | What the HUID is, and the change from 4 marks to 3 on 1 Jul 2021 | P1 | no |
| G7 | BIS Hallmarking overview: <https://www.bis.gov.in/hallmarking-overview/> | General context | P2 | no |
| ~~G8~~ | ~~Guidelines for Jewellers (2026)~~ | Dropped: jeweller-side rules (D-37) | — | no |
| ~~G9~~ | ~~IS 15820:2009 Hallmarking centres~~ | Dropped: centre rules (D-37) | — | no |

The v2 eval set has **no gold questions**, so the golden set needs about 15 new ones (handoff §4 step 5).

## 4. Shared: ISI mark and BIS law

| # | Document | What a consumer gets from it | P | v2 had? |
|---|---|---|---|---|
| L1 | Bureau of Indian Standards Act, 2016: <https://lddashboard.legislative.gov.in/sites/default/files/A2016-11_1.pdf> | Sections 17 and 29: misuse of the mark, penalties | P1 | yes |
| L2 | BIS (Conformity Assessment) Regulations, 2018 | How a licence works | P2 | yes |
| L3 | BIS Enforcement activities / complaints page: <https://bis.gov.in/consumer-overview/consumer-overviews/enforcement-activities> | How to report a fake ISI mark | P1 | yes |
| L4 | BIS apps page (BIS Care): <https://www.bis.gov.in/bis-apps/> | Verify an ISI licence number or HUID | P1 | partly |

## Totals

- **P1:** cement 9 (C9 counts as 4 PDFs), steel 6, gold 6, shared 3.
- **P2:** cement 3 (C3, C7, C8), steel 1 (S3), gold 1 (G7), shared 1 (L2).

## Before downloading

1. Check IS 1786 on the portal: is the fifth revision published? If it is, use it instead of the 2008 edition.
2. For S9, S10 and G3, download the Gazette text itself. Secondary sources disagree on the steel deferral periods and on how the 2026 gold amendments are numbered.

## Sources used for this draft

- BIS Scheme-I list: <https://www.bis.gov.in/product-certification/products-under-compulsory-certification/scheme-1/?lang=en>
- IS 269 consolidation (STI): <https://bis.gov.in/qazwsx/sti/STI_269_7_09092016.pdf>
- IS 1786 draft fifth revision (June 2025): <https://www.services.bis.gov.in/tmp/WCCED22027399_25062025_4.pdf>
- Steel QCO 2024: <https://taxguru.in/corporate-law/steel-steel-products-quality-control-order-2024.html> (secondary, use the Gazette)
- Steel QCO amendment, Nov 2025: <https://gazettetracker.com/g/CG-DL-E-20112025-267864>
- Gold hallmarking Fourth Amendment, 2026: <https://www.scconline.com/blog/post/2026/11/14/gold-hallmarking-district-list-fourth-amendment-order-2026/> (secondary)
- 9K hallmarking (July 2025): <https://www.business-standard.com/india-news/9-carat-gold-gets-bis-hallmarking-approval-affordable-jewellery-125072100728_1.html> (secondary)
- BIS Act, 2016, section 29: <https://www.advocatekhoj.com/library/bareacts/bureauofindianstandards/29.php>
