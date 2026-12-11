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
| 12 | Session 2 (new Mac): told the owner the nomic result; owner answered O-1, O-4, O-5, O-6 | Repo moved to `~/dev/FRIDAY.bis` (out of iCloud); Mongo/Redis dropped; badges kept (graph-backed); React Flow | `docs/01-decisions.md` D-31…D-34 |
| 13 | Researched and drafted the per-standard download list; owner set its scope | 24 P1 entries across cement, steel, gold and BIS law (IS 4031 counts once for 4 parts); 6 P2. IS 8112/12269 not needed (merged into IS 269:2015); 9K gold added to IS 1417 in Jul 2025 | `docs/06-download-list.md`, D-35…D-37 |
| 14 | Owner chose layout, tooling and API framework; built the skeleton, `config` and `trace` layers and Neo4j Docker | 10 tests pass; config and trace CLIs checked against a live Neo4j | D-38…D-40, §6 |
| 15 | Owner uploaded 49 files; inventoried them and ran 4 decision rounds on the dataset | 4 cement PDFs have no extractable text (compendium fallback); newer IS 2062/432 editions found; 7 gaps (Cement QCO, Hallmarking Order 2020, Steel QCO Aug 2024 + Nov 2025, IS 1786 amendments, BIS Act) | `docs/07-dataset-plan.md`, D-41…D-54 |
| 16 | Frontend (2026-12-11): research by 4 parallel agents, 3 decision rounds, build, Docker, tests | React + Vite + Tailwind v4 + React Flow 13 + ELK; teal + amber hero (D-101); Analyze, Knowledge Graph (this answer · conversation · all standards, open a standard), history, startup screen; nginx container on 127.0.0.1:5173 streams SSE unbuffered (checked with curl and the live test). Tests: 20 unit, 32 mocked Playwright (screenshots + WCAG 2.2 AA), 1 live end-to-end, 48-shot parallel sweep: all pass | `docs/09-frontend-research.md`, `docs/10-frontend-plan.md`, D-91…D-101, `frontend/README.md` |

## 3. Open items (blocking or pending)

Status as of 2026-12-11 (session 2):
1. **"run gemini" (owner's trigger word).** When the owner says it, resume the Gemini work paused for free-tier quota:
   - finish `python -m friday.retrieval embed gemini` (900 of 1,824 parts cached; the cache resumes) and score it with `python -m friday.eval retrieval` (D-70: replaces bge-base only above 94.5% hit@1);
   - re-score 3.5 Flash with `python -m friday.eval intent --models gemini-3.5-flash` on a small sample, after first making the scorer save after every question and report quota errors separately (the full run stalled on the free-tier limit).
2. **Graph traversal / retrieval method:** options presented to the owner on 2026-12-11; owner decides.
3. **Hallmarking districts:** waiting for the owner's download of the earlier amendment orders (D-61).
4. **Owner reviews:** `data/review/*.md` (flagged rows), `eval/golden-review.md` (draft-2 keys and intent labels; Flash-Lite disagreed with 9 labels, several defensibly).
5. **Repo is public**; secrets only in `~/dev/FRIDAY.bis/.env`. A stale clone at `~/Desktop/mini project/FRIDAY.bis` pushes to the same repo: never work there.

## 4. Next steps (in order; ask the owner before starting each)

Done: skeleton, config, trace, Neo4j Docker; dataset steps 1–9 (cement, steel, gold, law; districts pending); parts (step 7); loader (step 8, loaded and verified); golden set draft-2; search (D-67–D-70: bge-base, best-part scoring, 92.5% hit@1); Gemini + intent layers (D-71–D-73: 3.5-flash-lite → 3.5-flash; Flash-Lite 100% valid JSON, 84.2% intent, 98.2% category).

Traversal decided (D-74/D-75: MiniLM re-ranker). Answer graph decided (D-76–D-78). Next, in order (owner to confirm):
0. ~~**Record assembler + answer subgraph**~~ done 2026-12-11 (`friday.retrieval.assemble`; `python -m friday.eval assembly`: key facts complete 100% from the expected records and, after D-79, 100% end-to-end; median context ~17k chars, max ~101k). Was: per record type, fetch the complete record (rows, grades, amendments with history, QCO entries and deferral dates, supersession, related provisions) and the query-related subgraph; golden completeness check (every key fact present) and size check.
1. ~~**Retrieval combine step**~~ done (`friday.retrieval.retrieve`: vector search + MiniLM re-ranker + intent templates, merged and traced).
2. ~~**Guards**~~ done 2026-12-11 (`friday.guards`, D-80): normalise → PII redaction → injection (regex + ProtectAI DeBERTa, local) → topic (bge-base vs `topic_examples.json`), with the intent step as second line (fail closed). `python -m friday.eval guards`: 0 of 60 legitimate questions refused; of 15 that must be blocked, 9 blocked locally and the other 6 returned out_of_scope from the intent step.
3. ~~**Answer + fact check**~~ done 2026-12-11 (`friday.llm.answer`, `friday.factcheck`, D-81/D-82): claims cite node ids; ids, numbers, units, dates and codes are checked against stored values; failed claims removed, retry on the verdict, then Flash, then "couldn't confirm". `python -m friday.eval answers`: 53/53 answered, 4/4 guard questions refused, key facts 90.6% after review, 0 must-not breaches.
4. ~~**Pipeline + API**~~ done 2026-12-11 (`friday.pipeline`, `friday.api`, D-83–D-85): LangGraph, one node per step with a plain reasoning line; FastAPI with SSE `POST /api/ask`, `/api/health`, `/api/traces`; 4 questions/min per client; the trace keeps only the redacted question. Golden set now draft-3 (59 questions, G58/G59 for owner review).
5. ~~**End-to-end audit, sessions, graph endpoints, Docker**~~ done 2026-12-11 (D-86–D-90): four audits (retrieval and re-ranker, API and card, context and follow-ups, feature research; reports were in the session scratchpad, findings summarised in D-90 and §3); server sessions with a merged graph; whole-graph overview / node / expand endpoints; the backend, the one-off loader and Neo4j in Docker on one private network.
6. **Frontend** (D-16–D-18, D-34, D-76–D-78, D-86–D-88): API contract at the top of `backend/friday/api/app.py`; its container joins `infra/docker-compose.yml`.
7. Retrieval follow-ups from the audit, each needing the owner's choice: rank fusion of vector and re-ranker ranks instead of replacing (hit@3 83.6% → 90.9% on draft-3; amends D-75); rank template extras before the cut to 6; law/complaint templates; fix "not in the data" for 22K916, 24K, Grade I, sizes; trim context (median 22k chars); verdict consistency (1.5 g ring gave 4 different verdicts in 4 runs); fact check removed 8 true claims.

## 5. Things the owner explicitly does NOT want

- No chat history persistence, no PDF uploads (D-20), and no MongoDB or Redis (D-32).
- No in-memory store fallback; Neo4j is required (D-08).
- No Hindi or Kannada; English only (D-12).
- No ASCII or plain-text answer layouts in the UI; real UI components (D-16).
- No relying on "just ask the LLM" for safety checks (D-23, D-24).

## 6. Code status

| Layer | Status | Run it alone |
|---|---|---|
| `config` | Built and tested. Reads `.env` only; reports any `GOOGLE_API_KEY`/`GEMINI_API_KEY` in the shell as ignored; prints a key fingerprint, never the key | `uv run python -m friday.config --ping-neo4j` |
| `trace` | Built and tested. One JSON file per request under `traces/<date>/`, one step per layer, errors recorded | `uv run python -m friday.trace list` / `show <id>` |
| Neo4j | `infra/docker-compose.yml`, project `friday-bis`, ports on 127.0.0.1, 512 MB heap | see README |
| `preprocess`, `loader` | Built and tested; graph loaded and verified | `uv run python -m friday.loader verify` |
| `retrieval`, `intent`, `guards`, `llm`, `factcheck` | Built and tested | `uv run python -m friday.eval <step>` |
| `pipeline` | Built and tested | `uv run python -m friday.pipeline "question"` |
| `api` | Built and tested | `uv run uvicorn friday.api.app:app --host 127.0.0.1 --port 8000` |

Docker gotcha found in session 2: this Mac has leftover v2 containers and a v2 volume `friday_neo4j_data` from Compose project `friday`. v3 uses project `friday-bis` so the two never share data. Leave the v2 volume alone unless the owner says to delete it.
