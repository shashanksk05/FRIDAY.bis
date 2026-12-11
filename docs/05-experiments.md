# Experiments (2026-12-10, on the v2 data and code)

> Note (2026-12-12): `reference/friday-v2-snapshot/` was removed from the working tree. To read the files this page cites: `git checkout 6a8555c -- reference/`.

All experiments ran on the owner's old laptop (Intel i3-1005G1, CPU only) against `reference/friday-v2-snapshot/` with the in-memory store. How to rerun them: `experiments/README.md`.

## E1: First trace of one query (`probe.py`)
Query: "What is the 28-day compressive strength of 53 grade OPC under IS 269?" (no LLM).
- Path: `input_guard › condense › scope_guard › retrieve › add_named › expand_graph › generate › finish`.
- Raw top similarity 0.89; named `IS 269:2015`; graph `IS 269:2015, IS 8043:1991`.
- Hits:
  1. IS 269 Scope 1.421
  2. IS 269 Compressive strength 1.292
  3. IS 8043 Requirements 1.23
  4. **IS 4031 (Part 6) Certification and licence 1.209 (irrelevant)**
  5. IS 269 Physical 1.0
  6. Cement QCO Overview 1.0
  7. Cement QCO Key facts 1.0
- The extractive answer was cut mid-word and never stated 53 MPa.

## E2: Domain isolation (`domains.py`)

| Question | Top raw similarity | Result |
|---|---|---|
| Setting time of cement | 0.877 | All cement, correct (IS 4031 Part 5); one slot wasted on "Regulatory status" template text |
| Is ISI mark mandatory for cement? | 0.903 | All cement but the wrong standards (IS 3466 masonry, IS 6452 high-alumina) instead of IS 269, via shared "Marking and legal sale" template text |
| 22 carat gold hallmark purity | 0.798 | Refused (`no_context`); just under 0.82 (would pass on Neo4j's (1+cos)/2 scale) |
| Penalty for selling steel without ISI mark | 0.886 | **Leak**: the Cement QCO is the top hit (1.62), above all steel records, and appears on the graph |

## E3: Record sizes (`recsize.py`, `parent_exp.py`)
- As JSON (with keys), e5 tokenizer: median 1,440, p90 2,877, max 9,962 tokens (IS 1786). All 102 records exceed 512; total about 186k tokens.
- **As plain text** (the sections joined), the realistic measure: min 371, **median 684**, p90 1,016, max 2,493 (IS 1786).
  - Fit in 512: 26/102. Fit in 2,048: 101/102. Fit in 8,192: 102/102.
- Links in the v2 JSON: regs 143, refs 72, tests 154, covers 127, parents 22, params 432, products 102.

## E4: Parts → whole record, e5-small (`parent_exp.py`)
25 in-scope questions from `experiments/data/eval_questions.json`, ranked at record level, vector only (no keyword bonus).

| Method | hit@1 | hit@3 |
|---|---|---|
| Chunk top-k (best single chunk decides) | 22/25 (88%) | 24/25 (96%) |
| Parent: max of parts | 22/25 (88%) | 24/25 (96%) |
| **Parent: best part + 0.3 × mean(next two parts)** | **24/25 (96%)** | **25/25 (100%)** |
| One e5 vector per whole record (truncated at 512) | 18/25 (72%) | 25/25 (100%) |

- Tokens sent to the LLM for the top-3 *whole* records: median 2,795, max 5,070.
- Vector-only ranking (88%) beats v2's hybrid ranking (76% in audit 3), which confirms the keyword bonus hurts.
- Caveat: only 25 questions, so differences are 1–2 questions. Confirm on the ~50-question golden set (D-21).

## E5: nomic-embed-text-v1.5 long context (`nomic_exp.py`)
- Setup: `nomic-ai/nomic-embed-text-v1.5`, `max_seq_length=8192`, prefixes `search_document:` / `search_query:`, `trust_remote_code=True`.
  - Needs `einops`; it was installed to a side folder (`extlibs`), not the project venv.
  - The model's custom code calls `get_extended_attention_mask`, which newer transformers removed. The script patches it back.
- Cost on CPU: model load 12 s; **102 whole records 422 s; 587 parts 515 s**.

| Method | hit@1 | hit@3 |
|---|---|---|
| nomic: one vector per whole record | 16/25 (64%) | 22/25 (88%) |
| nomic: parts → whole record | 21/25 (84%) | 23/25 (92%) |
| nomic: both fused (RRF) | 17/25 (68%) | 22/25 (88%) |

Misses (one vector per record): #3→IS 12089, #4→IS 5516, #9→IS 432-1, #12→IS 4031-7, #16→BIS Act, #21→ISI Mark usage rules, #22→BIS Act, #23→FMCS, #24→IS 2062. Raw output: `experiments/data/nomic_exp_output.txt`.

**Conclusion:** a single long-context vector per record does worse than e5-small parts → whole record (96%/100%), and costs about 10× the CPU time. D-11 is confirmed; no long-context embedding is needed. Candidates still open for D-22: small English models.

## E6: Audit evaluations
- Retrieval eval, 31 questions with v2's hybrid ranking: `experiments/data/eval_results.json`. Summary in `docs/audit/03-retrieval.md`.
- Gemini real-output eval, 10 questions: `experiments/data/friday_gemini_audit.json`. Summary in `docs/audit/04-gemini-llm.md`.
- Graph payloads for 5 questions: `experiments/data/kg_out.txt`. Summary in `docs/audit/05-graph-frontend.md`.
