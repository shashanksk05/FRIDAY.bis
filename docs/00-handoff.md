# Handoff: status, progress and next steps

_Last updated: 2026-12-10. Written by Claude (Claude Code desktop app) at the end of the first working session._

## 1. Goal (the owner's words, lightly edited)

> Clean this project completely. 1) A proper subset of data in three categories: cement, steel and gold, from official BIS sources or APIs (if there's no API, give me links and I will download manually). 2) Convert it into standard sources like CSV, clean our Neo4j and load it. 3) Analyse whether records should be split into sub-chunks, because the whole record is needed to answer a query, and how logical connections between nodes are made (a preprocessing step before loading into Neo4j?). 4) Analyse how data is fed into the LLM, which should extract intent from the user query, query the pipeline for logical Graph-RAG results, receive the graph nodes and the reasoning for why they were chosen, and produce a final answer that is very readable for consumers.

The trigger for the rebuild: in v2, query output "is not user readable and the reasoning behind why it was chosen was not showcased properly in a human demoable format".

## 2. Progress log (session 1, 2026-12-10)

| # | Step | Result | Details |
|---|---|---|---|
| 1 | Located v2 | `Desktop/Friday-2/FRIDAY`, HEAD `6030ad7`, plus uncommitted edits | `docs/02-old-system.md` |
| 2 | Traced one query through v2 offline | The pipeline computes path, scores and reasons, but `api.py:_answer` drops them; the fallback answer is cut mid-word | `docs/02-old-system.md` §4 |
| 3 | Five parallel audits (data, storage, retrieval, Gemini/env, graph/UI) | Many High findings | `docs/03-audit-summary.md`, `docs/audit/*` |
| 4 | Domain-leak test | A steel penalty question returned the **cement** QCO as its top hit; a gold question was blocked only because it scored 0.798, just under the 0.82 threshold | `docs/05-experiments.md` E2 |
| 5 | Explained graph traversal to the owner | There is no real traversal: vector search, then a fixed 1-hop expansion and one hard-coded QCO hop; the domain filter exists but the frontend never sends it | `docs/02-old-system.md` §5 |
| 6 | Research: BIS sources, Graph-RAG frameworks, Neo4j import, chunking, intent routing | No public BIS API; manual download from official pages | `docs/04-research.md` |
| 7 | Decision rounds 1–7 (multiple choice) | 30+ decisions | `docs/01-decisions.md` |
| 8 | Measured record sizes | Plain text: median 684 tokens, max 2,493; 26/102 fit 512, 101/102 fit 2,048 | `docs/05-experiments.md` E3 |
| 9 | Retrieval experiment: parts → whole record | "Best part + support" ranking: **96% hit@1, 100% hit@3** vs 88%/96% (chunk-style) vs 72%/100% (one truncated e5 vector) | `docs/05-experiments.md` E4 |
| 10 | Owner chose "parts → whole record" and asked for the nomic long-context test | nomic needed a patch (`get_extended_attention_mask` was removed in newer transformers). **Result: nomic is worse.** One vector per record 64%/88%, parts → whole 84%/92%, fused 68%/88% (hit@1/hit@3), against e5-small parts → whole 96%/100%. CPU time: 7 min for records, 8.5 min for parts. D-11 confirmed; no long-context model needed. | `docs/05-experiments.md` E5 |
| 11 | Packaged everything into this repo for the move to a new computer | — | this file |

## 3. Open items (blocking or pending)

1. **Tell the owner the nomic result.** The run finished just before the handoff and the owner may not have seen it. nomic lost to e5-small (see the progress log, row 10). Nothing needs rerunning.
2. **Local folder for the new repo.** The owner gave the GitHub URL and said "a new folder locally", but named no path. Ask on the new computer. Recommend a folder **outside OneDrive**, because sync locks files that Docker, `node_modules` and `.venv` use heavily.
3. **The per-standard download list isn't produced yet.** Next deliverable for the owner (see §4 step 2).
4. **Repo visibility:** `FRIDAY.bis` is **public**. Confirm with the owner that this is intended before adding anything beyond public BIS material.

## 4. Next steps (in order; ask the owner before starting each)

1. **Ask the owner the open questions** in `docs/01-decisions.md` → "Still to decide" (start with O-1, the local folder).
2. **Download list.** For each category (cement, steel, gold), list the ~10–20 consumer-relevant standards and documents with the exact official page for each: standard number, title, and why a consumer needs it. Starting points are in `docs/04-research.md` §1. The owner downloads them (the BIS standard PDFs need a free login) and gives back the files or links.
   Candidate seeds, to be **confirmed by the owner**, from the v2 dataset and research:
   - Cement: IS 269 (OPC), IS 1489-1 (PPC fly ash), IS 455 (PSC), IS 16415 (composite), IS 8112/12269 (older 43/53-grade OPC numbers; verify whether they are fully merged into IS 269:2015), IS 4031 test parts, Cement QCO 2003.
   - Steel: IS 1786 (TMT bars), IS 2062 (structural), IS 432, the Steel QCOs.
   - Gold: IS 1417 (purity grades), IS 15820 (hallmarking centres), the HUID rules, the consumer-protection and complaints pages, Guidelines for Jewellers 2026.
3. **CSV schema.** Propose and agree the normalised tables (`standards.csv`, `requirements.csv`, `test_methods.csv`, `regulations.csv`, `sources.csv`, `links.csv`, and a parts table if needed) with columns, ID conventions and units. Ask before fixing it.
4. **Project skeleton.** Propose the layered folder structure (data → preprocessing/loader → retrieval → intent/LLM → guards → API → frontend, plus eval and trace). Ask before creating it.
5. **Golden question set.** About 50 questions across the three categories, each with expected standard, intent and key facts. `experiments/data/eval_questions.json` (31 v2 questions) is a starting point but covers cement/steel/ISI, **not gold**.
6. Then build layer by layer, checking each against the golden set.

## 5. Things the owner explicitly does NOT want

- No chat history persistence, no PDF uploads (decision D-20). It follows that MongoDB and Redis aren't needed, but **confirm** this (O-6).
- No in-memory store fallback; Neo4j is required (D-08).
- No Hindi or Kannada; English only (D-12).
- No ASCII or plain-text answer layouts in the UI; real UI components (D-16).
- No relying on "just ask the LLM" for safety checks (D-23, D-24).
