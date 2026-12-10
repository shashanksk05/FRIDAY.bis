# Decision log

All decisions were taken by the project owner on **2026-12-10** through multiple-choice questions after research. Each entry records the question, the options offered (★ = the recommended option), the owner's choice, and the reasoning. Where the owner wrote their own answer, it is quoted.

Status values: **Decided** · **Decided, to be confirmed** (inferred from another decision, so check it with the owner) · **Open**.

---

## A. Data

### D-01 Categories — Decided
Cement, steel and gold. Stated by the owner in the brief ("a proper subset of data of like 3 categories cement, steel and gold"). v2 had cement, steel and the ISI mark/regulations; gold is new.

### D-02 Gold scope — Decided: **consumer hallmarking** ★
- Options: ★ Consumer hallmarking · Consumer + jeweller rules (IS 15820, registration) · Gold + silver hallmarking (IS 2112).
- Covers: purity grades (14K/18K/22K…), what the hallmark shows, HUID and how to verify it in the BIS Care app, buyer rights and complaints.
- Why: FRIDAY is consumer-facing; jeweller and hallmarking-centre rules don't help a buyer.

### D-03 Depth per category — Decided: **consumer subset** ★
- Options: ★ ~10–20 key standards per category in full detail · Full catalogue with key ones in depth (BIS lists 161 cement and 1,282 metal/steel standards) · Everything in full.
- Why: v2's audit showed thin records and boilerplate hurt retrieval. A small, deep, consumer-relevant set gives better answers than a broad, shallow one.

### D-04 Allowed sources — Decided: **official only** ★
- Options: ★ Official only · Official + public.resource.org scans · Official + trusted secondary.
- Official means bis.gov.in, services.bis.gov.in, BIS standard PDFs (free after login), Ministry of Steel and Consumer Affairs, and the Gazette.
- Every record keeps its source URL and the date the owner checked it.
- Why: v2 had 37 records from law.resource.org scans, often old editions, and 6 records that used an old edition's values under a new edition's ID.

### D-05 Collection method — Decided: **link list + owner downloads** ★
- Options: ★ Agent gives exact links, owner downloads and shares · Scraper for BIS list pages + manual PDFs · Apply for the BIS MoU API.
- Why: there is no public BIS API (research §1); BIS standard texts need a login.

## B. Storage and loading

### D-06 Master data format — Decided: **normalised CSV tables** ★
- Options: ★ One CSV per entity (`standards.csv`, `requirements.csv` with each limit as a row, `test_methods.csv`, `regulations.csv`, `sources.csv`) + `links.csv` for every relationship · Excel workbook exported to CSVs · One wide CSV per category.
- Why: easy to validate, diff in Git, and load into Neo4j.

### D-07 Loader — Decided: **Python loader with validation** ★
- Options: ★ A Python script that validates (missing IDs, broken links, units, duplicates), stops on errors, then wipes and reloads Neo4j with constraints · Cypher `LOAD CSV` scripts · `neo4j-admin` bulk import.
- Why: v2's `ingest` without `--reset` left stale data but marked it current, and 38 links pointed at records that didn't exist. Validation must run *before* anything reaches the graph. Bulk import is meant for millions of rows; this dataset is thousands.

### D-08 In-memory fallback — Decided: **remove it, Neo4j required** ★
- Options: ★ Remove · Keep a read-only fallback built from the same CSVs.
- Why: in v2 the two stores scored differently (Neo4j returns (1+cos)/2, in-memory returns raw cosine), which broke the relevance threshold. It also doubled the code.

### D-09 Neo4j hosting — Decided: **local Docker** ★
- Options: ★ Local Docker · AuraDB Free · Both.
- Why: works offline at a demo, has no free-tier pauses, and wiping and reloading is fully under the owner's control. Bind the ports to 127.0.0.1; v2 exposed them on all interfaces with a default password.

## C. Records, links and retrieval

### D-10 How links are created — Decided: **explicit links + preprocessing** ★
- Options: ★ Every link in `links.csv`, plus a preprocessing step that standardises IDs, rejects dangling links and adds safe derived links (e.g. test method → its own standard node, product → governing order) · LLM extracts links and the owner reviews · Explicit links only.
- Owner's question was: "how are we implementing the logical connection between nodes, do we have to do a preprocessing step while uploading?" Answer: **yes**.
- v2 built relationships only from hand-typed JSON fields, using plain MERGEs, with no validation or derivation.

### D-11 Search unit vs answer unit — Decided: **search small parts, return the whole record** ★ (confirmed twice)
- Round 3 options: ★ Search small, answer whole · Graph only, no vectors · Keep text chunks.
- Round 8 options: ★ Parts → whole record · One vector per record (long-context model) · Both fused.
- Owner's concern: "we shouldn't divide into subchunks because they are all needed to answer the query… when any part of that record is found in the search the entire record must be retrieved… bring them back together."
- How it works:
  1. Parts (summary, each requirement, each section) are embedded only to *find* records.
  2. Each part links to its record with `(:Part)-[:PART_OF]->(:Standard)`.
  3. Scores are combined per record as best part + 0.3 × the mean of the next two parts.
  4. The **entire record** (all limits, tests and governing orders) goes to the LLM.
- Evidence (`docs/05-experiments.md`):
  - e5-small parts → whole record: **96% hit@1, 100% hit@3**.
  - Chunk-style ranking: 88% / 96%.
  - One e5 vector per record (truncated at 512): 72% / 100%.
  - nomic long-context single vector: **64% / 88%**; nomic parts → whole: 84% / 92%; fused: 68% / 88%.
  - The LLM receives about 2,800 tokens (median) for the top-3 whole records, max about 5,070.
- Why: whole records fit easily in the LLM's context but not in an embedding. A single long vector blurs small details such as one grade's limit.

### D-12 Languages — Decided: **English only**
- Options: ★ English + Hindi + Kannada · English + Hindi · English only.
- The owner chose English only, **against the recommendation**.
- Consequence: free to pick an English embedding model (D-22). Drop the Indic handling from v2.

### D-13 Limits storage — Decided: **each limit is its own node** ★
- Options: ★ Requirement nodes (metric, grade, value, unit, min/max, age) · Limits as text on the standard.
- Why: enables exact comparisons (Fe 500 vs Fe 500D), charts, and claim-level fact checking against stored values (D-26).
- v2 problems to avoid: the `grade` field held ages, sizes and conditions; units were mixed (MPa, kg/cm², N/mm²); some ranges were stored as text.

## D. Query pipeline and LLM

### D-14 Intent extraction and querying — Decided: **LLM intent JSON + fixed Cypher per intent** ★
- Options: ★ One Gemini call returns intent JSON, and each intent maps to a tested Cypher template · Text2Cypher · Agent with tools.
- The intent JSON holds category, intent type (limit / compare / is-it-legal / how-to-verify…), product, grade, IS number and out_of_scope.
- Why: reliable and explainable. The intent itself becomes step 1 of the "How FRIDAY found this" view. Text2Cypher can write wrong or unsafe queries.

### D-15 Framework — Decided: **LangGraph + neo4j-graphrag** ★
- Options: ★ LangGraph orchestration + the official `neo4j-graphrag` package (e.g. `VectorCypherRetriever` with a retrieval query that groups parts into parent records) · LangGraph + hand-written Cypher · LlamaIndex PropertyGraph.
- Why: LangGraph records each step for the reasoning view and per-layer debugging. `neo4j-graphrag` is first-party and supports vector search followed by a Cypher graph lookup.

### D-16 Consumer answer UI — Decided: **verdict card as a real UI component**
- Options: ★ Verdict card · Chat paragraph with citations · Fact sheet table.
- Owner's answer: **"Card but not ASCII proper frontend frameowork to the card"**. The preview in the question was an ASCII sketch; the owner wants a real component.
- Card contents:
  - a big plain verdict
  - a short explanation
  - "What to do" steps
  - a "Why we're sure" strip listing the standards used
  - the reasoning, collapsed (D-17)

### D-17 Reasoning display — Decided: **steps + highlighted graph** ★
- Options: ★ Collapsible plain-language step list + highlighted graph path with a reason on each node · Always-visible steps · Graph only.
- Example steps:
  1. Understood: legality question about OPC cement.
  2. Found IS 269 because it's the OPC standard (match 92%).
  3. Followed IS 269 → governed by → Cement QCO.
  4. Checked: every fact matches its source ✓.
- v2 gaps this fixes: `[n]` didn't open source n; scores above 1 were shown as 100%; no "why this node"; direct "governed by" edges were never drawn.

### D-18 Frontend stack — Decided: **React + TypeScript + shadcn/ui + Tailwind** ★
- Options: ★ shadcn/ui + Tailwind · Material UI · Keep v2's custom CSS.
- Graph library: React Flow (D-34).

### D-19 Follow-up questions — Decided: **yes, within the session only** ★
- Options: ★ Keep the conversation in page memory and use the last few turns in the intent step · No follow-ups.
- Nothing is saved after the tab closes.

### D-20 Features kept — Decided: **knowledge graph page + compare charts only**
- Multi-select. The owner kept "Knowledge graph page" and "Compare charts".
- The owner did **not** keep chat history or PDF uploads.
- Dropping history and uploads means MongoDB and Redis aren't needed: confirmed in D-32.
- Compliance badges: kept, driven by graph data (D-33).

### D-21 Evaluation — Decided: **automated golden question set** ★
- Options: ★ ~50 questions with expected standard, intent and key facts, run after every change · Golden set + LLM judge · Manual spot checks.
- Report: retrieval hit@k, intent accuracy, wrong numbers.

### D-22 Models — Decided: **choose by test results** ★
- Options: ★ Compare candidates on the golden set · Keep current (gemini-3.1-flash-lite + multilingual-e5-small) · Strongest Gemini.
- Candidates:
  - LLM: newer Gemini Flash-Lite vs Flash.
  - Embedding: English models such as bge-small/base-en vs e5-small. nomic was already tested and lost (D-11).

## E. Guardrails and output reliability

Owner's instruction on guardrails: *"Analyse how sophisticated these are… just asking the LLM to detect is not [enough]; if there is a framework for this to do before the LLM sees it then sure, and safe queries will be processed, and then the result is again checked. Also check how the output will be structured, because Flash-Lite models are usually bad at structured outputs."* The research is in `docs/04-research.md` §5–6.

### D-23 Prompt injection — Decided: **LLM Guard `PromptInjection` + regex** ★
- Options: ★ LLM Guard (ProtectAI DeBERTa-v3, runs locally, Apache licence) + v2's regex as an instant first check · Llama Prompt Guard 2 + regex · Both classifiers.
- Runs **before** Gemini; blocked questions never reach it.
- v2 had 9 regexes that any rewording bypassed.

### D-24 Off-topic — Decided: **local topic classifier + intent, fail closed** ★
- Options: ★ Local check · LLM Guard BanTopics · Intent step only.
- The local check compares the question's embedding with ~100 in-scope (cement/steel/gold) and out-of-scope example questions. Clear cases are decided locally; borderline ones go to the intent step, which must return `out_of_scope`.
- When unsure, refuse politely.
- v2 used a keyword shortcut (gameable: "is 269" in a cricket score passed), and its LLM classifier let questions through on error.

### D-25 Structured output reliability — Decided: **schema + validate + retry + escalate** ★
- Options: ★ This chain · Instructor library · Always use a stronger model for JSON.
- Mechanics:
  1. Small, flat Pydantic schemas sent as Gemini `response_schema`.
  2. Validate every reply.
  3. On failure retry once, then retry with a stronger Flash model.
  4. If that also fails, show a safe "couldn't confirm" card.
- A reply cut off at the token limit (`finish_reason == MAX_TOKENS`) counts as a failure.

### D-26 Fact check of the answer — Decided: **claim-by-claim against graph values** ★
- Options: ★ This · + NLI model (LLM Guard FactualConsistency) · + LLM judge.
- Gemini returns the answer as claims, each with the node IDs it relies on. Code checks every number, unit and IS code against those nodes' stored values (possible because of D-13). Failed claims are removed or marked "unconfirmed".
- v2 only checked that a number appeared *anywhere* in the context, which let a wrong penalty answer through.

### D-27 Personal data — Decided: **keep regex redaction** ★
- Options: ★ Regex (Aadhaar, PAN, GSTIN, phone, email) · LLM Guard Anonymize · Drop.

## F. Project, debugging, delivery

### D-28 Debugging — Decided: **local JSON trace + developer debug page** ★
- Options: ★ This · LangSmith · Both.
- Every request writes a trace: guard verdicts, intent JSON, Cypher run, nodes returned, prompt, raw Gemini reply, check results, timings. Each layer also gets a CLI command to run it alone.

### D-29 Audience — Decided: **demo on the owner's laptop** ★
- Options: ★ Laptop demo · Public website · Laptop now, public later.
- Consequence: no logins; rate limits only protect the Gemini quota.

### D-30 Repository and architecture — Decided
- Options offered: ★ Rewrite on a new branch · New repository · Refactor in place.
- Owner's answer: **"A new clean repository but every layer of the pipeline needs to be properly separated for layer debugging as well as the frontend and the preprocessing and the data and all proper layered project architecture."**
- Repository: <https://github.com/shashanksk05/FRIDAY.bis> (**public**), plus "a new folder locally". Local path: `~/dev/FRIDAY.bis` (D-31).

## G. Session 2 (2026-12-10, new Mac)

### D-31 Local folder (O-1) — Decided: **`~/dev/FRIDAY.bis`** ★
- Options: ★ `~/dev/FRIDAY.bis` · Keep on Desktop · Desktop with `.nosync` exclusions.
- Why: the Mac's Desktop is synced to iCloud, which can lock files that Docker, `node_modules` and `.venv` use heavily. GitHub is the backup.

### D-32 MongoDB and Redis (O-6) — Decided: **drop both** ★
- Options: ★ Drop both · Keep Redis only · Keep both.
- Confirms D-20's consequence: only Neo4j runs in Docker; the answer cache and rate limiter are in memory and reset on restart.

### D-33 Compliance badges (O-5) — Decided: **keep, driven by graph data** ★
- Options: ★ Keep, from graph data · Drop · Keep as in v2.
- A badge (e.g. "ISI mark mandatory") appears only when a governing-order node in the retrieved path backs it.

### D-34 Graph library (O-4) — Decided: **React Flow** ★
- Options: ★ React Flow · Cytoscape.js · vis-network.
- Why: nodes are real React components, matching shadcn/ui + Tailwind (D-18).

### D-35 Test-method standards — Decided: **only the key ones** ★
- Options: ★ Only IS 4031 Parts 3–6 · All listed (adds IS 4031 Part 2, IS 1608) · None.
- Why: these are the parts v2's eval questions use; less data to clean.

### D-36 Steel beyond bars and sections — Decided: **leave out for now** ★
- Options: ★ Leave out · Include IS 277 and IS 1239 · Roofing sheets only.
- Steel stays at TMT bars (IS 1786, IS 432-1) and structural steel (IS 2062) plus the QCOs.

### D-37 Jeweller and centre rules — Decided: **drop both** ★
- Options: ★ Drop Guidelines for Jewellers and IS 15820 · Jeweller guidelines only · Keep both.
- Why: strict D-02. Consumer facts come from IS 1417, the hallmarking FAQ and the consumer-protection page.

### D-38 Folder structure (O-7) — Decided: **one Python package, one sub-package per layer** ★
- Options: ★ `backend/friday/<layer>/`, each runnable via `python -m friday.<layer>` · Numbered top-level stages · Separate installable packages.
- Layers: `config`, `preprocess`, `loader`, `retrieval`, `guards`, `intent`, `llm`, `factcheck`, `pipeline`, `trace`, `api`. Top level: `data/`, `backend/`, `frontend/`, `eval/`, `infra/`.

### D-39 Python tooling — Decided: **uv** ★
- Options: ★ uv · pip + venv · Poetry.
- Why: fast installs and a lockfile (`backend/uv.lock`).

### D-40 API framework — Decided: **FastAPI** ★
- Options: ★ FastAPI · Litestar · Flask.
- Why: v2 used it, and its Pydantic models can be shared with the Gemini response schemas (D-25).

---

## Still to decide (ask the owner)

| ID | Question |
|---|---|
| O-2 | Exact standards per category: scope set by D-35…D-37 and `docs/06-download-list.md`; closes once the owner has downloaded them |
| O-3 | CSV schema: columns, ID format, units |
| O-8 | Gemini model and embedding model, after the golden-set comparison |
