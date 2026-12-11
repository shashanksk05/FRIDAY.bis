# Experiments

The scripts and raw outputs behind the v2 audit and the retrieval experiments of 2026-12-10. The findings and their analysis are in [`docs/05-experiments.md`](../docs/05-experiments.md) and [`docs/03-audit-summary.md`](../docs/03-audit-summary.md). This folder keeps the evidence so every number there can be reproduced.

These scripts target the **v2** code in [`reference/friday-v2-snapshot/`](../reference/friday-v2-snapshot/), not v3. The v3 evaluation lives in `backend/friday/eval` and [`eval/`](../eval/).

## Key results

| ID | Question | Finding |
|---|---|---|
| E2 | Do categories leak into each other in v2? | Yes: a steel penalty question returned the cement QCO as its top hit |
| E3 | How big are whole records? | Median 684 tokens, max 2,493; 101 of 102 fit in 2,048 tokens |
| E4 | Search small parts, return whole records? | **96 % hit@1, 100 % hit@3**, against 88 % / 96 % for chunk-style ranking. Adopted as D-11 |
| E5 | Would a long-context embedding model do better? | No: nomic scored 64–84 % hit@1, against e5-small's 96 %. No long-context model needed |

## Scripts

| Script | Purpose | Used for |
|---|---|---|
| `probe.py` | Trace one query through the v2 pipeline (no LLM) | E1 |
| `domains.py` | Domain-isolation check (cement / gold / steel) | E2 |
| `recsize.py` | Record sizes as JSON tokens, plus link counts | E3 |
| `parent_exp.py` | Parts → whole record against other rankings, with e5-small | E3, E4 |
| `nomic_exp.py` | Long-context nomic test | E5 |
| `run_eval.py`, `dbg.py`, `ca.py` | Retrieval audit (31 questions), debugging, `check_answer` probes | Audit 3 |
| `runq.py`, `cfgcheck*.py`, `extra.py` | Gemini and configuration audit (real Gemini calls) | Audit 4 |
| `kg_audit.py` | Graph and chart payloads | Audit 5 |
| `audit.py`, `audit2.py`, `audit3.py`, `a4.py`, `ids.py`, `ch.py` | Dataset and storage audits. Two auditors each wrote an `audit.py`; this is the last one saved | Audits 1–2 |

## Data

| File | Contents |
|---|---|
| `data/eval_questions.json` | 31 questions with expected standard ids (v2 ids; cement, steel and ISI mark, no gold) |
| `data/eval_results.json` | Per-question retrieval results from audit 3 |
| `data/friday_gemini_audit.json` | Real Gemini answers, paths and timings (no secrets) |
| `data/kg_out.txt` | Graph and chart payloads for 5 questions |
| `data/nomic_exp_output.txt` | Raw E5 output |

Timings in these files come from the old Windows laptop (Intel i3, no GPU).

## Reproducing

1. **Set up the v2 snapshot.**

   ```sh
   cd reference/friday-v2-snapshot
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   The Gemini audit scripts also need a `.env` with `GEMINI_API_KEY=...`.

2. **Fix the paths.** The scripts hard-code the old Windows paths of the v2 project root and of the session scratchpad where the eval JSON lived. Replace them with `reference/friday-v2-snapshot` and `experiments/data`.

3. **Run from the snapshot folder**, for example:

   ```sh
   python ../../experiments/scripts/parent_exp.py ../../experiments/data/eval_questions.json
   ```

4. **For E5**, `nomic_exp.py` also needs `pip install einops`, and downloads about 0.55 GB from Hugging Face. The script patches back a transformers function that the model's custom code still calls (see `docs/05-experiments.md` E5).
