import sys; sys.path.insert(0, r"C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY")
from backend.guardrails import check_answer as ca, cited_indexes as ci
ctx=("[1] IS 269:2015 > Compressive strength: 53 grade: at least 27 MPa at 3 days, 37 MPa at 7 days and 53 MPa at 28 days. 43 grade 43 MPa.\n\n"
     "[2] IS 1786:2008 > Mechanical properties: Fe 500D elongation at least 16 percent; Fe 500 at least 12 percent. Tested per IS 1608 (Part 1).\n\n"
     "[3] IS 4031 (Part 6):1988 > Testing: cubes tested at 3, 7 and 28 days.")
q="What is the 28 day strength of 53 grade OPC?"
cases={
 "good":"**In short:** 53 grade OPC needs at least 53 MPa at 28 days [1].",
 "swapped values (FN)":"**In short:** 53 grade OPC needs at least 43 MPa at 28 days [1].",
 "wrong citation idx (FN)":"53 grade OPC needs 53 MPa at 28 days [2].",
 "unit glued 60MPa (FN)":"53 grade OPC needs 60MPa at 28 days [1].",
 "invented grade Fe 550D (FN)":"Fe 550D bars need 16 percent elongation [2].",
 "invented part IS 4031 (Part 9) (FN)":"Strength is tested per IS 4031 (Part 9) [3].",
 "lowercase code 'is 456' (FN?)":"Design follows is 456 [1].",
 "Devanagari digits (FP)":"53 ग्रेड सीमेंट को 28 दिनों में कम से कम ५३ MPa चाहिए [1]।",
 "Devanagari code आईएस 456 (FN)":"डिज़ाइन आईएस 456 के अनुसार [1]।",
 "range citation [1-3] (FP)":"53 MPa at 28 days [1-3].",
 "fullwidth 【1】 (FP)":"53 MPa at 28 days 【1】.",
 "year bracket [2015] (FP)":"IS 269 [2015 edition] needs 53 MPa [1].",
 "user number echoed (FN)":"Yes, the penalty is 5 lakh [1].",
 "not-found escape with numbers":"I couldn't find the exact figure; probably 53 MPa.",
 "lakh vs 100000 (FP)":"Fine up to 2 lakh [1].",
}
for k,v in cases.items():
    qq = q + (" Is the penalty 5 lakh?" if "echoed" in k else "")
    c2 = ctx + ("\n\n[4] Penalty: fine up to Rs 2,00,000." if "lakh vs" in k else "")
    print(f"{k:38} -> {ca(v,c2,qq,4 if 'lakh vs' in k else 3)}   cited={ci(v,3)}")
