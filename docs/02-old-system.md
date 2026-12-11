# How FRIDAY v2 works

> Note (2026-12-12): `reference/friday-v2-snapshot/` was removed from the working tree. To read the files this page cites: `git checkout 6a8555c -- reference/`.

The code is in `reference/friday-v2-snapshot/`: v2 HEAD `6030ad7` of <https://github.com/shashanksk05/FRIDAY> plus uncommitted local edits to README, config.py, llm.py, docker-compose.yml, requirements.txt and tests/test_core.py. File:line references in the audit docs point into this snapshot.

## 1. Stack

FastAPI + Uvicorn · LangGraph pipeline · Neo4j 5 (Docker or AuraDB) **or** an in-memory store · `intfloat/multilingual-e5-small` embeddings (384 dimensions) · Google Gemini (`gemini-3.1-flash-lite`) via `google-genai` · React 18 + TypeScript (Vite), vis-network, Chart.js · optional MongoDB (uploads, history) and Redis (cache, rate limits) · pytest.

## 2. Data

There are 3 JSON files in `backend/data/` (cement 64, steel 29, isi 9 = 102 records: 80 standards + 22 regulations/guides). `data.py` adds generated "sections" to each record, and `chunking.py` packs sentences into ~220-word chunks with 30 words of overlap, splitting on `.` and `;`. That gives 587 chunks, 58% of them template text.

## 3. Query flow (`backend/pipeline.py`)

```
input_guard ─► condense ─► scope_guard ─► retrieve ─► add_named ─► expand_graph ─► generate ─► check_answer ─► finish
    │                          │              │  ▲                                     ▲   │          │
 blocked                   off topic       weak │  └── rephrase (once)                 └───┘ retry    │ fails again
    ▼                          ▼              ▼                                       once           ▼
   END                        END         no_context ─► END                               extractive ─► finish
```

| Node | What it does |
|---|---|
| `input_guard` | Length check; 9 injection regexes on the question and history |
| `condense` | Gemini rewrites a follow-up as a standalone query |
| `scope_guard` | Keyword regex passes BIS terms; otherwise Gemini decides IN/OUT of scope (lets it through on error) |
| `retrieve` | Vector search for k×5 chunks, + `0.8 × IDF-weighted keyword overlap`, `_diversify` caps repeated sections, `narrow_named` picks the IS parts the user named |
| `relevance` | If raw top similarity < 0.82 and no named standard: rephrase once, else `no_context` |
| `add_named` | Adds up to 3 chunks of each named standard (fake score 1.0) |
| `expand_graph` | 1-hop expansion of up to 4 standards; adds the single GOVERNED_BY regulation of the top standard plus 2 of its chunks |
| `generate` | Gemini answers from numbered excerpts with `[n]` citations, in an "In short / Key points / What to do / Good to know" layout |
| `check_answer` | Every IS code and number must appear *somewhere* in the context; citation indexes must be in range |
| `extractive` | Fallback: 3 raw clauses cut at 260 characters |
| `finish` | Graph = named standards + cited standards |

## 4. What the user received

`api.py:_answer` returns `answer, blocked_by, note, disclaimer, redacted, query_used, sources[n, standard_id, section, text, score], graph, charts`.

It **drops** `path`, `top_score`, the relevance floor, `named`, `retried`, why each hit was included, and the check results. The scores it does send are hybrid values that can exceed 1, and the UI clamps them to 100%. Citation buttons toggle the whole source list instead of showing source n.

First manual trace ("28-day strength of 53 grade OPC under IS 269", run without the LLM):
- path `input_guard › condense › scope_guard › retrieve › add_named › expand_graph › generate › finish`
- top raw similarity 0.89, named `IS 269:2015`
- hit 4 was "IS 4031 (Part 6) › Certification and licence", which is irrelevant
- the fallback answer was cut mid-word ("soundnes [1]")

## 5. "Graph traversal" in v2 (answer given to the owner)

There is **no BFS/DFS/PageRank traversal**. It works in three stages:

1. **Seed** by dense vector search (exact scan in memory; approximate cosine index in Neo4j) + an IDF-weighted keyword bonus + diversification + a 0.82 relevance gate.
2. **Inject** standards named by IS number (regex) and the *one* GOVERNED_BY regulation of the top standard.
3. **Expand** each chosen standard by a single Cypher pattern comprehension, **depth 1 only**:
   `SPECIFIES→Parameter`, `TESTED_BY→TestMethod`, `REFERS_TO→Standard`, `APPLIES_TO→Product`, `GOVERNED_BY|CERTIFIED_UNDER|LEGAL_BASIS|ISSUED_UNDER→Regulation`, `COVERS` (first 12).

The expanded facts feed the graph and charts; **Gemini only sees text chunks**.

**Domain isolation** (the owner asked: "if the user asks about cement, how do we ensure it doesn't use gold?"):
- The API accepts `domain=cement|steel|isi|uploads` and the store filters on it.
- The **frontend never sends it**, so every search covers every domain.
- The only barriers are semantic similarity and the 0.82 gate.
- Gold was simply absent from the data.

Measured leak: "Penalty for selling steel without ISI mark" ranked the **Cement** QCO first (see `05-experiments.md` E2).

## 6. Neo4j schema written by v2 (`backend/stores.py`)

```
(:Standard {id, number, title, year, summary, domain, product, status, amendments, supersedes, scheme, qco, qco_status,
            licence, marking, sale_rule, source_*, last_verified, stub})
   -[:APPLIES_TO]->(:Product {name})   -[:SPECIFIES]->(:Parameter {id="std|metric|grade|age", ...})
   -[:TESTED_BY]->(:TestMethod {id, name})   -[:REFERS_TO]->(:Standard {stub:true})
   -[:HAS_CHUNK]->(:Chunk {id, text, section, standard_id, domain, embedding[384]})
   -[:GOVERNED_BY|CERTIFIED_UNDER|LEGAL_BASIS|ISSUED_UNDER]->(:Regulation {..., facts_json})
(:Regulation)-[:COVERS]->(:Standard|:Regulation)
(:FridayMeta {id:'dataset', fingerprint})
```

Constraints: unique ids on Standard, Regulation, Chunk, Parameter, TestMethod, Product.name. Vector index `chunk_embedding`, cosine, 384 dimensions. TestMethod nodes are never linked to the Standard nodes with the same ID.
