"""BIS Act 2016, BIS Rules 2018, Hallmarking Order 2020, Hallmarking Regulation amendments and BIS guidance
(dataset step 5; D-55, D-56, D-60, D-63).

Claude typed each provision from the source; pages are looked up with `page_of`. `confidence` is `law` for
Acts, Rules, Regulations and Orders, and `guidance` for BIS circulars, guidelines and the Brief (D-55: the
Gazette wins; claims found only in guidance are flagged). Run from the repo root:

    python3 -I data/transcribe/law.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import num, page_of, write_folder  # noqa: E402

ACT, SACT = "law:BIS-Act-2016", "src:BIS-Act-2016"
RULES, SRULES = "law:BIS-Rules-2018", "src:BIS-Rules-2018"
HMO, SHMO = "reg:SO-205E-2020", "src:SO-205E-2020-Hallmarking-Order"
HMO4, SHMO4 = "reg:SO-5997E-2026", "src:SO-5997E-2026-Hallmarking-Order-Amendment-4"
REGS = "law:BIS-HM-Regs-2018"
R21, S21 = "law:BIS-HM-Regs-2018:A2021", "src:BIS-HM-Regulations-Amendment-2021"
R22, S22 = "law:BIS-HM-Regs-2018:A2022", "src:BIS-HM-Regulations-Amendment-2022"
R26, S26 = "law:BIS-HM-Regs-2018:A2026", "src:BIS-HM-Regulations-Amendment-2026"
HUID, SHUID = "ref:BIS-HUID-Circular-2021", "src:BIS-HUID-Circular-2021"
BRIEF, SBRIEF = "ref:BIS-Hallmarking-Brief-2026", "src:BIS-Hallmarking-Brief-2026-10"
OLD, SOLD = "ref:BIS-Old-Gold-Testing", "src:BIS-Old-Gold-Testing-Guidelines"


class Provisions:
    def __init__(self):
        self.rows = []

    def add(self, reg, key, *, topic, rule, original, source, find=None, page=None, value=None, unit="",
            condition="", clause, amended_by="", history="", confidence="law", review="", note=""):
        if page is None:
            page = page_of(source, find)
        self.rows.append({
            "id": f"prov:{reg.split(':', 1)[1]}:{key}", "regulation_id": reg, "topic": topic, "plain_rule": rule,
            "original_text": original, "value": num(value), "unit": unit, "condition": condition,
            "amended_by": amended_by, "history": history, "clause": clause, "source_id": source, "page": str(page),
            "confidence": confidence, "review": review, "review_note": note,
        })


def bis_act_rules():
    p = Provisions()
    # ---- BIS Act 2016
    p.add(RULES, "standards_voluntary_unless_mandated", topic="Are Indian Standards compulsory?", source=SRULES,
          rule="Indian Standards are voluntary unless a contract, a law or a government order makes them binding.",
          original="the Indian Standards are voluntary and their implementation depends on adoption by concerned "
                   "parties. An Indian Standard shall be binding if it is stipulated in a contract or referred to in "
                   "a legislation or made mandatory by specific orders of the Government.",
          clause="Rule 24", find="Indian Standards are voluntary")
    p.add(ACT, "no_copying_standards", topic="Copying Indian Standards",
          rule="Nobody may publish or reproduce an Indian Standard without BIS permission; a personal copy is allowed.",
          original="No individual shall, without the authorisation of the Bureau, in any manner or form, publish, "
                   "reproduce or record any Indian Standard ... Provided that nothing in this sub-section shall "
                   "prevent any individual from making a copy of Indian Standard for his personal use.",
          source=SACT, clause="Section 11", find="without the authorisation of the Bureau")
    p.add(ACT, "licence_or_certificate", topic="Getting BIS certification (business)",
          rule="A maker whose product meets an Indian Standard may apply for a BIS licence to use the Standard Mark "
               "(ISI mark) or a certificate of conformity, subject to conditions and fees set by regulations.",
          original="A person may apply for grant of licence or certificate of conformity ... if the goods, article, "
                   "process, system or service conforms to an Indian Standard.",
          source=SACT, clause="Section 13", find="may apply for grant of licence or certificate of conformity")
    p.add(ACT, "hallmark_certified_outlets", topic="Hallmarking: who may sell",
          rule="For precious-metal articles notified by the government, sale can be made compulsory only through "
               "BIS-certified outlets, after testing and hallmarking at a BIS-recognised centre.",
          original="The goods or articles notified in sub-section (1) may be sold through retail outlets certified by "
                   "the Bureau after such goods or articles have been assessed for conformity ... and marked with "
                   "Hallmark ... make it compulsory for the sellers ... to be sold only through certified sales outlets",
          source=SACT, clause="Section 14(1)–(3)", find="may be sold through retail outlets certified by the Bureau")
    p.add(ACT, "hallmark_only_recognised_centres", topic="Hallmarking: who may mark",
          rule="Only BIS-recognised assaying and hallmarking centres may apply a hallmark, and only to articles that "
               "actually meet the standard.",
          original="No testing and marking centre or assaying and hallmarking centre, other than the recognised by "
                   "the Bureau, shall ... use, affix, emboss, engrave, print or apply in any manner the Standard Mark, "
                   "including the Hallmark ... unless such goods or article conforms to the relevant standard.",
          source=SACT, clause="Section 14(6), 14(8)", find="other than the recognised by")
    p.add(ACT, "no_sale_without_certification", topic="Hallmarking: selling",
          rule="Nobody may import, distribute, sell, store or display notified precious-metal articles except under "
               "BIS certification, and a certified jeweller may sell them only if they are hallmarked and meet the "
               "standard.",
          original="No person shall import, distribute, sell, store or exhibit for sale, any goods or article under "
                   "sub-section (1) of section 14, except under certification from the Bureau.",
          source=SACT, clause="Section 15", find="except under certification from the Bureau")
    p.add(ACT, "compulsory_certification_power", topic="Compulsory ISI mark (QCOs)",
          rule="The central government can make the ISI mark compulsory for any goods (for health, safety, "
               "environment, unfair trade practices or national security) through a Quality Control Order.",
          original="it may, after consulting the Bureau, by an order published in the Official Gazette, notify ... "
                   "goods or article ... which shall conform to a standard and direct the use of the Standard Mark "
                   "under a licence or certificate of conformity as compulsory",
          source=SACT, clause="Section 16", find="direct the use of the Standard Mark under a licence")
    p.add(ACT, "no_sale_without_isi", topic="Compulsory ISI mark (QCOs)",
          rule="Goods under a Quality Control Order may not be made, imported, sold, hired, stored or displayed for "
               "sale without the Standard Mark under a valid licence, and the mark may only be used on goods that "
               "meet the standard.",
          original="No person shall manufacture, import, distribute, sell, hire, lease, store or exhibit for sale any "
                   "such goods ... (a) without a Standard Mark, except under a valid licence",
          source=SACT, clause="Section 17(1)", find="without a Standard Mark, except under a valid licence")
    p.add(ACT, "no_false_claims", topic="False ISI claims",
          rule="Nobody may advertise or label goods as meeting an Indian Standard, or use the Standard Mark or an "
               "imitation of it, without a valid BIS licence or certificate.",
          original="No person shall make a public claim, through advertisements, sales promotion leaflets, price "
                   "lists or the like, that his goods ... conforms to an Indian standard ... without having a valid "
                   "certificate of conformity or licence",
          source=SACT, clause="Section 17(2)–(3)", find="No person shall make a public claim")
    p.add(ACT, "seller_duties", topic="Seller's duties",
          rule="The licence holder stays responsible for quality; sellers must buy ISI-marked goods only from "
               "licence holders and check the required labels and markings before selling.",
          original="The licence holder shall, at all times, remain responsible for conformance ... It shall be the "
                   "responsibility of the distributor or the seller ... to ensure that goods ... carrying the "
                   "Standard Mark are purchased from certified body or licence holder.",
          source=SACT, clause="Section 18(1)–(3)", find="remain responsible for conformance")
    p.add(ACT, "recall_and_remedies", topic="Defective ISI-marked goods",
          rule="If ISI-marked goods fail the standard, BIS can order the maker to stop sales and recall them, and to "
               "repair, replace or reprocess them, pay the consumer compensation, or be liable for injury caused.",
          original="the Bureau shall direct the certified body or licence holder or his representative to— (a) "
                   "repair or replace or reprocess ... (b) pay compensation to the consumer as may be prescribed by "
                   "the Bureau; or (c) be liable for the injury caused",
          source=SACT, clause="Section 18(6)–(7)", find="pay compensation to the consumer as may be prescribed")
    p.add(ACT, "indian_standard_name", topic="Misuse of the BIS name",
          rule="Nobody may use a name resembling BIS, or 'Indian Standard' in a business name, trade mark or patent "
               "title, without BIS permission.",
          original="No person shall, with a view to deceive or likely to deceive the public, use without the previous "
                   "permission of the Bureau ... the name which contains the expression \"Indian Standard\"",
          source=SACT, clause="Section 26", find="with a view to deceive or likely to deceive the public")
    p.add(ACT, "inspection_search_seizure", topic="BIS enforcement powers",
          rule="BIS certification officers can inspect, take samples, and search and seize goods where the Standard "
               "Mark or hallmark rules are broken.",
          original="If the certification officer has reason to believe that any goods ... in relation to which the "
                   "contravention ... has taken place are secreted in any place, premises or vehicle, he may enter "
                   "into and search such place",
          source=SACT, clause="Sections 27–28", find="may enter into and search such place")
    p.add(ACT, "penalty_copy_or_name", topic="Penalties", value=5, unit="lakh INR",
          rule="Copying standards without permission or misusing the BIS / 'Indian Standard' name: fine up to "
               "₹5 lakh.",
          original="shall be punishable with fine which may extend to five lakh rupees",
          condition="Sections 11 and 26(1)", source=SACT, clause="Section 29(1)", find="may extend to five lakh rupees")
    p.add(ACT, "penalty_hallmark_prison", topic="Penalties", value=1, unit="year",
          rule="Hallmarking offences (unrecognised centre marking, marking non-conforming gold, selling notified "
               "articles without certification): up to 1 year in prison, or a fine, or both.",
          original="shall be punishable with imprisonment for a term which may extend to one year",
          condition="Sections 14(6), 14(8) and 15", source=SACT, clause="Section 29(2)",
          find="may extend to one year")
    p.add(ACT, "penalty_hallmark_fine", topic="Penalties", value=1, unit="lakh INR",
          rule="Fine for hallmarking offences: at least ₹1 lakh, up to five times the value of the goods involved.",
          original="with fine which shall not be less than one lakh rupees, but may extend up to five times the value "
                   "of goods or articles produced or sold or offered to be sold or affixed or applied with a Standard "
                   "Mark including Hallmark",
          condition="If the value cannot be found, the previous year's turnover is taken", source=SACT,
          clause="Section 29(2)", find="not be less than one lakh rupees")
    p.add(ACT, "penalty_isi_prison", topic="Penalties", value=2, unit="years",
          rule="Selling or making goods under a Quality Control Order without a valid ISI licence (or misusing the "
               "mark): up to 2 years in prison, or a fine, or both. The offence is cognizable.",
          original="Any person who contravenes the provisions of section 17 shall be punishable with imprisonment for "
                   "a term which may extend up to two years", condition="Section 17", source=SACT,
          clause="Section 29(3)–(4)", find="may extend up to two years")
    p.add(ACT, "penalty_isi_fine_first", topic="Penalties", value=2, unit="lakh INR",
          rule="Fine for ISI-mark offences: at least ₹2 lakh for a first offence (₹5 lakh for repeat offences), up "
               "to ten times the value of the goods.",
          original="fine which shall not be less than two lakh rupees for the first contravention and not be less "
                   "than five lakh rupees for the second and subsequent contraventions, but may extend up to ten times "
                   "the value of goods", condition="Section 17; repeat offences at least ₹5 lakh", source=SACT,
          clause="Section 29(3)", find="not be less than two lakh rupees")
    p.add(ACT, "company_officers_liable", topic="Penalties",
          rule="If a company breaks the Act, its responsible directors and managers are also liable.",
          original="every director, manager, secretary or other officer of the company who, at the time the offence "
                   "was committed, was in charge of ... shall be deemed to be guilty of the offence",
          source=SACT, clause="Section 30", find="every director, manager, secretary")
    p.add(ACT, "compensation_for_injury", topic="Compensation",
          rule="A licence holder who sold non-conforming ISI-marked goods must compensate the consumer for any injury "
               "they caused.",
          original="the certified body or licence holder or his representative shall be liable to compensate the "
                   "consumer for the injury caused by such non-conforming goods",
          source=SACT, clause="Section 31", find="liable to compensate the consumer")
    p.add(ACT, "who_can_complain", topic="Complaints",
          rule="A court can act on a complaint from BIS, a senior police officer, an authorised authority, a "
               "government officer, any consumer, or any association.",
          original="No court shall take cognizance of any offence punishable under this Act save on a complaint made "
                   "by— (a) or under the authority of the Bureau; or (b) any police officer ... (e) any consumer; or "
                   "(f) any association.",
          source=SACT, clause="Section 32(2)", find="(e) any consumer")
    p.add(ACT, "compounding", topic="Settling offences (business)",
          rule="A first offence punishable with a fine can be settled (compounded) with BIS instead of prosecution; "
               "the amount cannot exceed the maximum fine.",
          original="any offence committed for the first time, punishable under this Act, not being an offence "
                   "punishable with imprisonment only, or with imprisonment and also with fine, may ... be compounded",
          source=SACT, clause="Section 33", find="be compounded by an officer so authorised")
    p.add(ACT, "appeals", topic="Appeals (business)",
          rule="A business affected by a BIS decision on licences, hallmarking certification or compulsory "
               "certification can appeal to the BIS Director General, and then to the central government.",
          original="Any person aggrieved by an order made under section 13 or sub-section (4) of section 14 or section "
                   "17 of this Act may prefer an appeal to Director General of the Bureau",
          source=SACT, clause="Section 34", find="may prefer an appeal to Director General")

    # ---- BIS Rules 2018
    p.add(RULES, "inspection_anywhere", topic="BIS enforcement powers",
          rule="BIS can inspect goods that claim or need the ISI mark at the factory (in India or abroad), at entry "
               "into India, or where they are sold or used.",
          original="The inspections may be carried out in India or outside India at place of manufacture before "
                   "dispatch, or at the place of its entry into India, or at place of its sale or use in India.",
          source=SRULES, clause="Rule 34", find="at place of manufacture before")
    p.add(RULES, "appeal_period", topic="Appeals (business)", value=90, unit="days",
          rule="Appeal to the BIS Director General within 90 days of the order (later if there is sufficient cause); "
               "the appeal is decided within 90 days of filing.",
          original="may prefer an appeal to the Director General within ninety days from the date of the order",
          source=SRULES, clause="Rule 37(1), (4)", find="within ninety days from the date of the order")
    p.add(RULES, "appeal_fee", topic="Appeals (business)", value=2000, unit="INR",
          rule="An appeal to the Director General costs ₹2,000.",
          original="Every appeal made under sub-rule (1) shall be accompanied by a fee of two thousand rupees",
          source=SRULES, clause="Rule 37(3)", find="fee of two thousand rupees",
          note="Amount printed in words ('two thousand').")
    p.add(RULES, "second_appeal_period", topic="Appeals (business)", value=60, unit="days",
          rule="A further appeal against the Director General's order goes to the central government within 60 days.",
          original="may prefer an appeal to the Central Government ... within a period of sixty days from the date of "
                   "such order", source=SRULES, clause="Rule 37(6)", find="within a period of sixty days from")
    p.add(RULES, "compensation_amount", topic="Compensation", value=2, unit="times",
          rule="If BIS orders compensation for a non-conforming ISI-marked product, the seller pays the consumer "
               "twice the selling price plus the testing charges.",
          original="the compensation payable in such case shall be two times the selling price of the non-conforming "
                   "goods, article, process, system or service, and the testing charges",
          source=SRULES, clause="Rule 49(1)", find="two times the selling price")
    p.add(RULES, "compensation_gold", topic="Compensation", value=2, unit="times",
          rule="For gold or other precious-metal articles below their declared purity, compensation is twice the value "
               "of the purity shortfall for the article's weight, plus the testing charges.",
          original="in case of precious metal article not conforming to the relevant standards, such compensation shall "
                   "be two times the amount of difference calculated on the basis of shortage of purity for the weight "
                   "of such article sold and the testing charges",
          condition="Example: a 10 g '22K' chain found to be 20K: twice the gold value of the purity difference for "
                    "10 g, plus testing charges", source=SRULES, clause="Rule 49(1) proviso",
          find="shortage of purity")
    p.add(RULES, "compensation_how_to_apply", topic="Compensation",
          rule="Apply to BIS with your documents and a test report from a BIS-run or BIS-recognised laboratory "
               "(for gold, a BIS-recognised hallmarking centre).",
          original="Every application for compensation shall be made in the form as specified by the Bureau ... "
                   "including the test report ... issued by any laboratory maintained or recognised by the Bureau.",
          source=SRULES, clause="Rule 49(2)", find="Every application for compensation")
    p.add(RULES, "compensation_decision_time", topic="Compensation", value=60, unit="days",
          rule="The head of the BIS regional office decides a compensation claim within 60 days, after hearing the "
               "seller.", original="the authority shall decide the application within sixty days of its filing",
          source=SRULES, clause="Rule 49(3)", find="within sixty days of its filing")
    p.add(RULES, "compensation_payment_time", topic="Compensation", value=30, unit="days",
          rule="The seller must pay within 30 days (extendable by 30 days for genuine hardship), or BIS may cancel "
               "their licence.",
          original="fails or refuses to pay the amount of compensation ... within a period of thirty days from the "
                   "date of passing of the order, the Bureau may cancel the licence",
          source=SRULES, clause="Rule 49(4)", find="within a period of thirty days from the date of passing")
    p.add(RULES, "compounding_amounts", topic="Settling offences (business)", value=50, unit="% of maximum fine",
          rule="Compounding costs 50% of the maximum fine, with minimums of 25% of the fine for section 29(1), "
               "₹1 lakh for 29(2) and ₹2 lakh for 29(3); pay within 30 days.",
          original="fifty percent of the maximum and subject to minimum of twenty-five percent of the applicable fine "
                   "... subject to a minimum of one lakh rupees ... subject to a minimum of two lakh rupees",
          source=SRULES, clause="Rule 50(8)", find="fifty percent of the maximum")
    regs = [
        {"id": ACT, "kind": "act", "number": "Act No. 11 of 2016", "title": "Bureau of Indian Standards Act, 2016",
         "issued": "2016-03-21", "published": "2016-03-21", "in_force_from": "",
         "summary": "The law behind BIS: Indian Standards, the ISI mark and hallmark, compulsory certification "
                    "through Quality Control Orders, seller duties, recalls, compensation, penalties and appeals.",
         "source_id": SACT},
        {"id": RULES, "kind": "rules", "number": "G.S.R. 584(E)", "title": "Bureau of Indian Standards Rules, 2018",
         "issued": "2018-06-25", "published": "", "in_force_from": "",
         "summary": "Rules under the BIS Act: standards are voluntary unless mandated, inspections, appeals "
                    "(90 days, ₹2,000), compensation (twice the price or twice the purity shortfall, plus testing "
                    "charges) and compounding. Our copy includes amendments up to September 2020.",
         "source_id": SRULES},
    ]
    write_folder("bis-act-rules", {"regulations": regs, "provisions": p.rows})
    return regs


def hallmarking():
    p = Provisions()
    p.add(HMO, "in_force", topic="Mandatory hallmarking", value=None,
          rule="Mandatory hallmarking of gold jewellery and artefacts came into force on 15 January 2021 (enforced "
               "district by district from 23 June 2021).",
          original="It shall come into force with effect from the 15th day of January, 2021.", source=SHMO,
          clause="1(2)", find="15th day of January, 2021",
          note="The 23 June 2021 start in 256 districts comes from the BIS Brief (guidance).")
    p.add(HMO, "registered_jewellers_only", topic="Mandatory hallmarking",
          rule="Gold jewellery and artefacts may be sold only by BIS-registered jewellers through certified outlets, "
               "must meet IS 1417 and must carry a hallmark.",
          original="shall be sold only by registered jewellers through certified sales outlets ... shall conform to "
                   "the corresponding Indian Standard ... and shall bear hallmark under a certificate of registration",
          condition="In the districts listed in the Order's Annexure (latest list: S.O. 5997(E), 398 districts)",
          source=SHMO, clause="2(1)–(2)", find="sold only by registered jewellers")
    exemptions = [
        ("export", "Articles for export made to a foreign buyer's specification.",
         "any article meant for export, which conforms to any specification required by the foreign buyer", None, ""),
        ("under_2g", "Articles weighing less than 2 grams.", "an article with weight less than two grams", 2, "g"),
        ("in_transit_to_ahc", "Articles being brought from abroad to an Indian hallmarking centre for hallmarking.",
         "an article which is in course of consignment from outside India to an assaying and hallmarking centre in "
         "India", None, ""),
        ("medical_scientific", "Articles for medical, dental, veterinary, scientific or industrial use.",
         "any article which is intended to be used for medical, dental, veterinary, scientific or industrial purposes",
         None, ""),
        ("gold_thread", "Gold thread.", "any article of gold thread", None, ""),
        ("unfinished", "Unfinished articles meant for further manufacture.",
         "any manufactured article which is not substantially complete, and which is intended for further "
         "manufacture", None, ""),
        ("bullion", "Gold bullion in any shape (bar, plate, sheet, foil, rod, wire, strip, tube or coin).",
         "gold bullion in any shape of bar, plate, sheet, foil, rod, wire, strip, tube or coin", None, ""),
    ]
    for i, (key, rule, orig, val, unit) in enumerate(exemptions):
        letter = "abcdefg"[i]
        p.add(HMO, f"exemption_{key}", topic="Hallmarking exemptions", rule=f"Exempt: {rule}", original=orig,
              value=val, unit=unit, source=SHMO, clause=f"2(3)({letter})", find=orig[:40])
    p.add(BRIEF, "exemption_kundan_polki_jadau", topic="Hallmarking exemptions", confidence="guidance",
          rule="The BIS Brief also lists Kundan, Polki and Jadau articles as exempt.",
          original="Key exemptions ... include ... gold articles below 2 grams, Kundan/Polki/Jadau articles ...",
          source=SBRIEF, clause="Hallmarking", find="Kundan/Polki/Jadau", review="flagged",
          note="Not in the 2020 Order text we hold; it may come from a later amendment or BIS guideline we don't have "
               "(D-55). Answers must say it comes from BIS guidance.")
    p.add(HMO, "enforcement", topic="Mandatory hallmarking",
          rule="BIS enforces the order; a state or union-territory consumer-affairs officer of Joint Secretary rank "
               "or above can also enforce it. Breaches are punished under the BIS Act.",
          original="the Bureau of Indian Standards shall be the certifying and enforcing authority and an officer not "
                   "below the rank of Joint Secretary of the Department having administrative control over consumer "
                   "affairs in the Government of the State or Union Territory shall also be the enforcing authority",
          source=SHMO, clause="3–4", find="shall also be the enforcing authority")
    p.add(HMO4, "district_list", topic="Mandatory hallmarking", value=398, unit="districts",
          rule="Mandatory hallmarking applies in 398 districts across 26 states and union territories (list "
               "replaced on 2 November 2026).",
          original="for the ANNEXURE, the following ... shall be substituted",
          source=SHMO4, clause="2", find="for the ANNEXURE", review="flagged",
          note="398 is the count of Annexure rows (D-52); the per-district rows load with the district step. The BIS "
               "Brief (Oct 2026) still says 392.")

    # ---- Hallmarking Regulations amendments
    p.add(R21, "registration_lifetime", topic="Jeweller registration",
          rule="A jeweller's BIS registration to sell hallmarked jewellery is valid for life (no renewal).",
          original="for the words \"a period of five years\", the word \"lifetime\" shall be substituted",
          history="Before October 2021: valid for 5 years.", source=S21, clause="Reg. 4(2)",
          find="the word “lifetime” shall be substituted")
    p.add(R21, "corporate_registration", topic="Jeweller registration", value=5, unit="outlets",
          rule="A jeweller with five or more outlets in India can take one corporate-level registration for all of "
               "them.",
          original="If a jeweller has five or more outlets anywhere in India, he can opt for the certificate of "
                   "registration at corporate level", source=S21, clause="Reg. 3(4)", find="five or more outlets")
    p.add(R21, "alteration_limit_share", topic="Altering hallmarked jewellery", value=50, unit="% of weight",
          rule="A jeweller may alter hallmarked jewellery by up to 50% of its weight or 2 g, whichever is lower, and "
               "stays responsible for its purity.",
          original="Alteration in the hallmarked jewellery upto fifty per cent. of the weight of jewellery or upto two "
                   "grams, whichever is lower, shall be permitted subject to the responsibility of purity on the "
                   "jeweller.", source=S21, clause="Reg. 5(3A)", find="Alteration in the hallmarked jewellery")
    p.add(R21, "alteration_limit_grams", topic="Altering hallmarked jewellery", value=2, unit="g",
          rule="The alteration limit is 2 g when that is lower than half the article's weight.",
          original="upto two grams, whichever is lower", source=S21, clause="Reg. 5(3A)",
          find="Alteration in the hallmarked jewellery")
    p.add(R21, "fee_relaxation", topic="Hallmarking fees",
          rule="BIS may relax the hallmarking fee when needed.",
          original="The Bureau may relax the hallmarking fee specified under sub-regulation (10) as and when required.",
          source=S21, clause="Reg. 10(10A)", find="may relax the hallmarking fee")
    fees = [
        ("fee_gold_per_article", "Hallmarking fee a jeweller pays a hallmarking centre for each gold article.", 75,
         "Rs. 75/- per article", 45, "1(a)(i)"),
        ("fee_gold_min_consignment", "Minimum hallmarking fee for a gold consignment.", 200,
         "minimum fee for a consignment as Rs. 200/-", 200, "1(a)(ii)"),
        ("levy_gold_per_article", "BIS levy on a hallmarking centre for each gold article.", 7.5,
         "Rs. 7.5/- per article", 4.5, "1(b)(i)"),
        ("fee_silver_per_article", "Hallmarking fee a jeweller pays for each silver article.", 35,
         "Rs. 35/- per article", 35, "2(a)(i)"),
        ("fee_silver_min_consignment", "Minimum hallmarking fee for a silver consignment.", 150,
         "minimum fee for a consignment as Rs. 150/-", 150, "2(a)(ii)"),
    ]
    for key, rule, v, orig, old, clause in fees:
        p.add(R26, key, topic="Hallmarking fees", rule=rule + " Taxes extra.", original=orig, value=v, unit="INR",
              amended_by=R26, history=f"Under the 2022 schedule: Rs. {num(old)}." if old != v else
              "Same in the 2022 schedule.", source=S26, clause=f"Schedule IV, {clause}", find="Schedule IV")

    # ---- Guidance (confidence = guidance)
    p.add(HUID, "huid_marking", topic="What a hallmark shows", confidence="guidance", value=6, unit="characters",
          rule="Since 1 July 2021 a gold hallmark has three parts: the BIS logo, the purity in karat and fineness "
               "(e.g. 22K916), and a six-character HUID unique to the article.",
          original="this system shall be implemented in AHC with effect from 1st July, 2021 ... the marking shall be "
                   "of three marks: BIS Logo; purity in carat and fineness; six digit UID number",
          source=SHUID, clause="2", find="1st July, 2021",
          note="IS 1417 A1 (law) has the same three marks; the six-character length comes from this circular.")
    p.add(BRIEF, "verify_huid", topic="Checking a hallmark", confidence="guidance",
          rule="Consumers can check any HUID in the BIS Care app ('Verify HUID'); since 8 June 2026 the app can also "
               "show the article's photo and weight recorded at hallmarking.",
          original="The HUID can be verified through the Verify HUID feature of the BIS Care App ... A provision for "
                   "photographs and automatic weight-capture of hallmarked gold articles was deployed w.e.f. 08 June "
                   "2026, also available on BIS Care APP for verification by consumer before sale.",
          source=SBRIEF, clause="Hallmarking", find="Verify HUID feature")
    p.add(BRIEF, "shop_display", topic="Buying jewellery", confidence="guidance",
          rule="A registered jeweller's shop must display the BIS 'Hallmarked Jewellery Available for Sale' sign and "
               "registration certificate, the hallmark components, hallmarking charges and BIS Care information, "
               "and keep a 10x magnifying glass and a weighing balance for customers.",
          original="A registered jeweller shall maintain the required display and verification facilities at the sales "
                   "outlet, including the BIS “Hallmarked Jewellery Available for Sale” display ... 10X magnifying "
                   "glass, suitable weighing balance", source=SBRIEF, clause="Hallmarking",
          find="10X magnifying glass")
    p.add(BRIEF, "invoice", topic="Buying jewellery", confidence="guidance",
          rule="The bill must list each article separately with its net gold weight, purity (karat and fineness) and "
               "hallmarking charge, and say that the buyer can get purity checked at any BIS-recognised centre.",
          original="For sale invoices, separate article description, net precious-metal weight, purity/caratage & "
                   "fineness and hallmarking charges are required; the invoice shall also mention that the consumer "
                   "can get purity verified at any BIS-recognized AHC.", source=SBRIEF, clause="Hallmarking",
          find="For sale invoices")
    p.add(OLD, "old_gold_testing", topic="Testing your gold", confidence="guidance",
          rule="Anyone can take their own jewellery (hallmarked or not) to a BIS-recognised hallmarking centre for a "
               "purity test; it is weighed in front of you, checked by XRF and then by fire assay, and you get a "
               "test report.",
          original="Consumer can bring one or multiple pieces of jewellery lying with them for testing to BIS "
                   "recognized Assaying and hallmarking centre (AHC).", source=SOLD, clause="a–h",
          find="Consumer can bring one or multiple pieces")
    p.add(OLD, "old_gold_fee", topic="Testing your gold", confidence="guidance", value=45, unit="INR",
          rule="The testing charge is ₹45 per article, with a minimum of ₹200 per lot.",
          original="AHC shall charge Rs 45 per article for testing from consumer, however the minimum charges for one "
                   "lot shall be Rs 200.", source=SOLD, clause="k", find="Rs 45 per article", review="flagged",
          note="The guideline is undated; ₹45 matches the 2022 hallmarking fee, so this charge may have been revised "
               "with the 2026 fee (₹75). Check before quoting.")
    p.add(OLD, "old_gold_sample", topic="Testing your gold", confidence="guidance", value=500, unit="mg",
          rule="Fire assay removes about 300–500 mg of the article; the pure gold recovered (cornet) and leftover "
               "scrapings are returned, usually the same day. XRF alone checks only the surface (±5 ppt) and cannot "
               "give a purity certificate.",
          original="Around 300 mg to 500 mg of sample is required to ascertain purity of gold jewellery by fire "
                   "assaying.", source=SOLD, clause="l(iv)–(v)", find="300 mg to 500 mg")

    regs = [
        {"id": HMO, "kind": "order", "number": "S.O. 205(E)",
         "title": "Hallmarking of Gold Jewellery and Gold Artefacts Order, 2020", "issued": "2020-01-15",
         "published": "2020-01-15", "in_force_from": "2021-01-15",
         "summary": "Makes hallmarking compulsory for gold jewellery and artefacts sold by registered jewellers in "
                    "the notified districts, with seven exemptions (export, under 2 g, in transit to a hallmarking "
                    "centre, medical/scientific use, gold thread, unfinished articles, bullion).",
         "source_id": SHMO},
        {"id": HMO4, "kind": "amendment_order", "number": "S.O. 5997(E)",
         "title": "Hallmarking of Gold Jewellery and Gold Artefacts (Fourth Amendment) Order, 2026",
         "issued": "2026-11-02", "published": "2026-11-02", "in_force_from": "2026-11-02",
         "summary": "Replaces the Order's district list: 398 districts in 26 states and union territories. "
                    "Previous amendment: S.O. 4345(E), 3 August 2026.", "source_id": SHMO4},
        {"id": REGS, "kind": "regulations", "number": "F. No. BS/11/05/2018",
         "title": "Bureau of Indian Standards (Hallmarking) Regulations, 2018", "issued": "2018-06-14",
         "published": "2018-06-14", "in_force_from": "",
         "summary": "Jeweller registration, hallmarking centres and fees. The principal text is not in our sources "
                    "(D-63); its consumer rules come from the amendments.", "source_id": ""},
        {"id": R21, "kind": "amendment_regulations", "number": "F. No. BS/11/05/2018",
         "title": "BIS (Hallmarking) Amendment Regulations, 2021", "issued": "2021-10-27", "published": "2021-10-27",
         "in_force_from": "2021-10-27", "summary": "Lifetime jeweller registration, corporate registration, the "
         "alteration rule (50% or 2 g) and off-site hallmarking centres.", "source_id": S21},
        {"id": R22, "kind": "amendment_regulations", "number": "F. No. BS/11/05/2018",
         "title": "BIS (Hallmarking) Amendment Regulations, 2022", "issued": "2022-03-04", "published": "2022-03-04",
         "in_force_from": "2022-03-04", "summary": "Fee schedule: gold Rs 45 per article (minimum Rs 200); replaced "
         "in 2026.", "source_id": S22},
        {"id": R26, "kind": "amendment_regulations", "number": "F. No. BS/11/05/2018",
         "title": "BIS (Hallmarking) Amendment Regulations, 2026", "issued": "2026-09-14", "published": "2026-09-14",
         "in_force_from": "2026-09-14", "summary": "Current fee schedule: gold Rs 75 per article (minimum Rs 200), "
         "silver Rs 35 (minimum Rs 150), plus taxes.", "source_id": S26},
        {"id": HUID, "kind": "guidance", "number": "HMD/14:44", "title": "BIS circular on HUID-based hallmarking",
         "issued": "2021-06-18", "published": "", "in_force_from": "2021-07-01",
         "summary": "Three-part hallmark with a six-character HUID from 1 July 2021.", "source_id": SHUID},
        {"id": BRIEF, "kind": "guidance", "number": "", "title": "BIS Brief on Hallmarking Scheme (October 2026)",
         "issued": "2026-10-15", "published": "", "in_force_from": "",
         "summary": "BIS overview of the scheme: exemptions, registration, HUID verification, shop and invoice "
                    "requirements, fees. Guidance only; its district count (392) is older than the Gazette (398).",
         "source_id": SBRIEF},
        {"id": OLD, "kind": "guidance", "number": "", "title": "Guidelines on testing of old gold lying with consumers",
         "issued": "", "published": "", "in_force_from": "",
         "summary": "How a consumer can get their own jewellery tested at a BIS-recognised hallmarking centre.",
         "source_id": SOLD},
    ]
    links = [{"from_id": r, "rel": "AMENDS", "to_id": REGS, "valid_from": d, "valid_until": "", "source_id": s,
              "clause": "", "note": ""} for r, d, s in ((R21, "2021-10-27", S21), (R22, "2022-03-04", S22),
                                                         (R26, "2026-09-14", S26))]
    links.append({"from_id": HMO4, "rel": "AMENDS", "to_id": HMO, "valid_from": "2026-11-02", "valid_until": "",
                  "source_id": SHMO4, "clause": "", "note": ""})
    links.append({"from_id": R22, "rel": "SUPERSEDED_BY", "to_id": R26, "valid_from": "2026-09-14",
                  "valid_until": "", "source_id": S26, "clause": "Schedule IV", "note": "Fee schedule replaced"})
    links.append({"from_id": HMO, "rel": "REQUIRES_STANDARD", "to_id": "std:IS-1417-2016", "valid_from": "2021-01-15",
                  "valid_until": "", "source_id": SHMO, "clause": "Table", "note": "IS 1417 as amended from time to time"})
    write_folder("hallmarking", {"regulations": regs, "provisions": p.rows, "links": links})


if __name__ == "__main__":
    bis_act_rules()
    hallmarking()
    print("wrote bis-act-rules, hallmarking")
