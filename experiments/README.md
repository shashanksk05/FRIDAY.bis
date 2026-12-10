# Experiments

Throwaway scripts from the 2026-12-10 audit and research session. They target the **v2** code (`reference/friday-v2-snapshot/`), not v3. Keep them as evidence and as a starting point for the v3 golden-set runner (D-21).

## Rerunning on a new machine
1. Set up the v2 snapshot:
   ```
   cd reference/friday-v2-snapshot
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   Add a `.env` with `GEMINI_API_KEY=...`, needed only for the Gemini audit scripts.
2. The scripts hard-code the old Windows paths, `C:\Users\Shashank\OneDrive\Desktop\Friday-2\FRIDAY` (the project root) and `...\scratchpad` (where the eval JSON lived). Replace them with your paths (`reference/friday-v2-snapshot` and `experiments/data`).
3. Run with the snapshot as the working directory, e.g. `python ..\..\experiments\scripts\parent_exp.py ..\..\experiments\data\eval_questions.json`.
4. `nomic_exp.py` also needs `pip install einops` and downloads about 0.55 GB from Hugging Face.

## Scripts
| Script | Purpose | Result |
|---|---|---|
| `probe.py` | Trace one query through the v2 pipeline (no LLM) | E1 |
| `domains.py` | Domain-isolation check (cement / gold / steel) | E2 |
| `recsize.py` | Record sizes as JSON tokens + link counts | E3 |
| `parent_exp.py` | Parts → whole record vs other rankings, e5-small | E3, E4 |
| `nomic_exp.py` | Long-context nomic test | E5 |
| `run_eval.py`, `dbg.py`, `ca.py` | Retrieval audit (31 questions), debugging, check_answer probes | audit 3 |
| `runq.py`, `cfgcheck*.py`, `extra.py` | Gemini/config audit (real Gemini calls) | audit 4 |
| `kg_audit.py` | Graph/chart payloads | audit 5 |
| `audit.py`, `audit2.py`, `audit3.py`, `a4.py`, `ids.py`, `ch.py` | Dataset and storage audits (two auditors both wrote an `audit.py`; this is the last one saved) | audits 1–2 |

## Data
| File | Contents |
|---|---|
| `data/eval_questions.json` | 31 questions with expected standard IDs (v2 IDs; cement/steel/ISI, no gold) |
| `data/eval_results.json` | Per-question retrieval results from audit 3 |
| `data/friday_gemini_audit.json` | Real Gemini answers, paths, timings (no secrets) |
| `data/kg_out.txt` | Graph and chart payloads for 5 questions |
| `data/nomic_exp_output.txt` | Raw E5 output |
