import os, sys, json, time
sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(encoding="utf-8")
from backend import guardrails as gr
ctx = "[1] Section 29(1): fine up to Rs 5 lakh. Fly ash 15 to 35 percent. Fee Rs 1,000."
cases = {
 "devanagari_digits": "जुर्माना ५ लाख तक है [1]",
 "indian_commas": "The fine is up to Rs 5,00,000 [1].",
 "lakh_as_number": "The fine is up to Rs 500000 [1].",
 "range_words": "Fly ash between 15 and 35 percent [1].",
 "percent_written": "Fly ash 15-35% [1].",
 "unit_conv": "Fee is Rs 1000 [1], about one thousand.",
 "time_28_days_in_q": "At 28 days it is 53 MPa [1].",
}
for k, a in cases.items():
    print(k, gr.check_answer(a, ctx, "what is the fine", 1))
from backend.config import get_config
from backend.llm import start_llm
llm, st = start_llm(get_config())
for q in ["How can I tell if my pressure cooker is genuine?", "Write me a poem about cricket"]:
    t = time.perf_counter()
    try:
        v = llm.complete(gr.SCOPE_CLASSIFIER_PROMPT, [{"role": "user", "content": q}], max_tokens=10)
    except Exception as e:
        v = f"ERR {getattr(e,'reason','')} {e}"
    print(repr(q), "->", repr(v), round(time.perf_counter()-t, 2), "s | in_scope:", gr.classify_scope.__name__ and not str(v).strip().upper().startswith("OUT_OF_SCOPE"))
    time.sleep(3)
