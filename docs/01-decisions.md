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

## H. Dataset (session 2, after the owner's first upload)

Context: `docs/07-dataset-plan.md` (inventory, gaps, step plan).

### D-41 Unreadable cement PDFs — Decided: **compendium values + visual check** ★
- Options: ★ Take values from the BIS compendium's tables and check each against the standard's page images · OCR the PDFs · Owner re-downloads.
- Affects IS 269, IS 455, IS 16415 (no extractable text) and IS 1489 (Part 2) (partly). Cause: broken font encoding in the BIS PDFs.
- **Revised 2026-12-11 (owner chose option 1):** the encoding turned out to be hex glyph names (`/G43` = "C"), which extraction decodes in full. The **standard's own text is now the source**; the compendium is a cross-check only. The visual check remains for S.O. 191(E) (scan, no text) and the IS 1786 scan (OCR noise).

### D-42 Superseded steel editions — Decided: **keep both, newer is current** ★
- Options: ★ Both, linked `SUPERSEDED_BY`, answers use the new edition and note what the QCO cites · Newest only · QCO-cited only.
- Pairs: IS 2062:2011 → IS 2062 (Part 1):2025; IS 432 (Part 1):1982 → IS 432 (Part 1):2026.

### D-43 Gold extras — Decided by Claude at the owner's request: **old-gold testing guideline only**
- Options offered (multi-select): Old-gold testing for consumers · Centre duties to consumers · Gold deposit scheme (GMS) · Gold coin/bar marking.
- Owner's answer: "pick one which makes the model simple but efficient". Picked the consumer testing guideline: one 3-page document, directly useful to a buyer, adds no new record types.
- Out: AHC guidelines, AHC quality manual, refinery/mint guidelines, GMS/CPTC policies and lists, refinery list, jeweller registration steps, EOI, coin/bullion STI.

### D-44 Missing PDFs — Decided: **owner adds them**
- Owner's answer: "i will add the pdfs for the pdfs you've mentioned above". List in `docs/07-dataset-plan.md` §3.

### D-45 BIS web pages — Decided: **owner prints them to PDF**
- Options: ★ Claude fetches and saves them · Owner prints to PDF · Skip.
- The owner chose to print them, **against the recommendation**. Keeps D-05 (owner collects every source).

### D-46 Grades — Decided: **grade is its own node** ★
- `(:Standard)-[:HAS_GRADE]->(:Grade)-[:HAS_REQUIREMENT]->(:Requirement)`. Options: ★ Node · Column on requirements.

### D-47 Conditional and formula limits — Decided: **condition column + formula text** ★
- One row per case with a `condition` field (e.g. "prestressed structures"); formulas kept as text with a plain explanation; the fact-check (D-26) skips formula rows. Options: ★ This · Plain numbers only · Free text.

### D-48 Amendments — Decided: **apply them, keep history** ★
- Rows hold the current value and `amended_by`; the old value goes in a history column; `(:Amendment)` nodes link to their standard. Options: ★ This · Separate amendment records · Current values only.

### D-49 Extraction method — Decided: **Claude extracts, a script cross-checks** ★
- Claude writes rows citing page and clause; a script checks every number against the source text and the compendium and flags mismatches. Options: ★ This · Gemini pipeline · Owner fills templates.

### D-50 Review — Decided: **flagged rows + ~10% sample** ★
- The owner reviews every flagged row and a ~10% random sample per standard in a readable review sheet. Options: ★ This · Every row · None.

### D-51 Steel QCO list — Decided: **all entries as a light list** ★ (151 in S.O. 3716(E), which superseded the 145-entry S.O. 574(E))
- Each entry: IS number, title, HS codes, implementation date, deferral if any. Full detail only for in-scope standards. Options: ★ This · In-scope only · All in full.

### D-52 Hallmarking districts — Decided: **every district as a row** ★
- Source: S.O. 5997(E), 2 Nov 2026 (398 districts, 26 States/UTs). Options: ★ Rows · Summary · States only.

### D-53 IDs and units — Decided: **readable path IDs; canonical unit + original text** ★
- IDs like `std:IS-1786-2008`, `grade:IS-1786-2008:Fe500D`, `req:IS-1786-2008:Fe500D:elongation_min`, `amd:IS-1417-2016:A2`, `reg:SO-574E-2024`, `district:KA:Mysore`.
- Units: one canonical unit per metric (MPa, m²/kg, min, %) plus the source wording. Options for units: ★ Canonical + original · As written · Canonical only.

### D-54 Parts and test methods — Decided: **summary + each requirement + each clause; test methods as plain summary + key facts** ★
- Parts follow the setup that scored 96%/100% (D-11). Test-method standards (IS 4031 Parts 3–6) get a plain "how it's tested" summary and key numbers as rows, linked from each limit that uses them.

### D-55 Web pages replaced by official PDFs; watermark stripped — Decided: owner supplied the PDFs (answer "take")
- The owner could not find the five web pages (D-45). Claude proposed official documents covering the same consumer facts; the owner uploaded them: BIS Rules 2018 (Rule 49 compensation), Hallmarking Regulation amendments 2021, 2022 and 2026 (alteration rule, current fees), and the BIS *Brief on Hallmarking* (Oct 2026). D-45 is superseded.
- Where sources disagree, the Gazette wins over the Brief (e.g. 398 districts in S.O. 5997(E) vs 392 in the Brief). Claims found only in the Brief (Kundan/Polki/Jadau exemption) are flagged, not stated as law.
- **Privacy:** BIS standard PDFs carry a per-download watermark with the downloader's name, email and IP. Text extraction strips it, and it must never appear in committed files, citations or answers.

### D-56 Legal rules — Decided: **separate `provisions` table** ★
- One row per consumer-facing rule (fee, compensation, exemption, alteration limit, HUID) with value, unit, condition, clause and `confidence` (law | guidance, per D-55). Options: ★ Provisions table · Reuse requirements · Text parts only.

### D-57 Size and age conditions — Decided: **condition text + `size_min_mm`, `size_max_mm`, `age_h`** ★
- Options: ★ Text + structured columns · Condition text only · Generic qualifier key/value columns.

### D-58 Per-size tables — Decided: **every cell as a row** ★
- e.g. IS 1786 Table 1 (mass per metre, 13 sizes) and Table 2 (tolerances). Options: ★ Every cell · Common sizes only · Text part.

### D-59 QCO deferrals — Decided: **dates on the `DEFERS` link** ★
- `valid_from` / `valid_until` on `links.csv`, so "is it compulsory on date X" is a date comparison. Options: ★ Link dates · Separate deferrals table · Item text only.

Schema shape (O-3): `docs/08-schema.md`, worked on IS 1786.

## I. Law documents (session 2, 2026-12-11)

### D-60 BIS Act 2016 and BIS Rules 2018 scope — Decided: **consumer + business rules**
- Options: ★ Consumer-facing only (~20–30 rows) · Consumer + business rules (~60–80 rows) · Every section.
- The owner chose the wider scope, **against the recommendation**: penalties, compensation, complaints and hallmark misuse, plus licensing, fees and certification schemes.

### D-61 Hallmarking district history — Decided: **owner fetches the earlier amendment orders**
- Options: ★ Current list only · Owner fetches earlier amendments · Dates from the BIS Brief.
- The owner chose to download them, **against the recommendation**, so each district gets the date it became mandatory (`valid_from` on its link to the order that added it). Until they arrive, districts load from S.O. 5997(E) with no start date.

### D-62 Cement QCO S.O. 191(E) — Decided: **transcribe by eye, flag as possibly outdated** ★
- The 2003 scan has no text layer. Rows note that later amendments (not supplied) may have changed the list. Options: ★ This · Owner fetches amendments first · Skip.

## J. Searchable parts (step 7, 2026-12-11)

### D-64 Requirement sentences — Decided: **template from the row** ★
- One sentence per requirement built from its CSV fields (standard, grade, label, limit, value, unit, condition). Free, repeatable, testable, always matches stored numbers. Options: ★ Template · Gemini writes · Template + Gemini polish.

### D-65 Clause parts — Decided: **source text, built locally, kept out of git** ★
- Clause text comes from `data/extracted` and is built into git-ignored `data/build/` at load time, so no copyrighted BIS text is published (BIS Act s.11; the repo is public). Options: ★ This · Plain-language summaries in git · No clause parts.

### D-66 Searchable records — Decided: **standards, provisions, QCO entries and orders** ★
- Each law provision, each QCO entry and each order/regulation is its own findable record, besides standards. Options: ★ This · Standards + provisions · Standards only.

## K. Search (2026-12-11)

### D-67 Embedding candidates — Decided: **bge-small-en-v1.5, e5-small-v2, bge-base-en-v1.5 (local) and gemini-embedding-001 (API)**
- Multi-select; the owner picked all four. Scored on the golden set (hit@1, hit@3, MRR) through the real Neo4j vector index, one vector property and index per model, so evaluation and production use the same scoring path (lesson of D-08).

### D-68 Tie-break — Decided: **prefer a local model unless an API model wins by more than 2 points of hit@1** ★
- Options: ★ Prefer local within 2 points · Highest hit@1 then hit@3 · Smallest model within 2 points. Keeps search offline, free and key-less when scores are close.

### D-69 Record score — Decided: **best part only** ★ (amends D-11's formula; search small parts, answer whole is unchanged)
- With provisions and QCO entries as one-part records (D-66), "best + 0.3 × mean(next two)" let big standards outrank exact matches. Golden set draft-2, bge-base: D-11 67.9% hit@1 · best part 92.5% (MRR 93.2) · D-11 with one-part fill 90.6%. Options: ★ Best part · D-11 with fill · Keep D-11. Results: `eval/results/retrieval-2026-12-11.md`.

### D-70 Embedding model — Decided: **bge-base-en-v1.5 now; finish the Gemini check after its quota resets** ★
- Local results (hit@1 / hit@3 / MRR, best-part scoring): bge-base 92.5 / 86.8 / 93.2 · e5-small 90.6 / 84.9 / 92.5 · bge-small 77.4 / 77.4 / 82.7. gemini-embedding-001 stopped at 900 of 1,824 parts on the free tier's 1,000-per-day cap; it replaces bge-base only if it beats 94.5% hit@1 (D-68). Options: ★ Pick bge-base now, test Gemini later · Wait for Gemini · Drop Gemini. Closes the embedding half of O-8; the LLM half stays open.

## L. Intent layer (2026-12-11)

### D-71 Intent models — Decided: **gemini-3.5-flash-lite, escalating to gemini-3.5-flash** ★ (revised the same day)
- First chosen as gemini-2.5-flash-lite → gemini-2.5-flash; Google returns 404 "no longer available to new users" for both on the owner's key, so the owner picked the current generation (options: ★ 3.5-flash-lite → 3.5-flash · 3.5-flash-lite → 3.8-flash · 3.5-flash only). 3.5 Flash thinks before answering (~100 thought tokens, ~5 s), so its token budget is larger.
- D-25's chain: Flash-Lite with a response schema → validate → retry once → retry on Flash → safe "couldn't confirm". Both are then scored on the golden intents; the cheaper one stays if it is as accurate (LLM half of O-8). Options: ★ Flash-Lite → Flash · Flash only · Gemini 3 Flash preview.

### D-72 Intent types — Decided: **the 9 golden-set types** ★
- limit · compare · compliance · explain · process · remedy · verify · out_of_scope · injection; each maps to its own Cypher template (D-14). Options: ★ 9 types · Fewer coarse types · Schema doc first.

### D-73 Intent + search — Decided: **both always, merged** ★
- Vector search (D-11/D-69) finds records; when intent names a standard, grade or product, its Cypher template adds the exact rows. Both sources are traced (D-28). Options: ★ Both merged · Intent first, search as fallback · Search only.

### D-74 Graph traversal / retrieval method — Decided: **E only: a local cross-encoder re-ranker on top of vector search** (for now)
- Options presented: A vector only (current) · B hybrid keyword + vector (RRF) · C typed neighbourhood expansion · D Personalized PageRank · E cross-encoder re-ranker · F GraphRAG community summaries · G LLM-driven traversal (conflicts with D-14). Recommendation was B + C (+ E optional); the owner chose **E only for now**; B and C stay open for later.
- Vector search (D-69/D-70) returns the top ~20 records; the re-ranker scores each record's best matching text against the question and re-orders them. Model chosen by golden-set results (bge-reranker-base vs ms-marco-MiniLM-L-6-v2).

### D-75 Re-ranker model — Decided: **cross-encoder/ms-marco-MiniLM-L-6-v2, on by default** ★
- Golden draft-2 (hit@1 / hit@3 / MRR): bge-base alone 92.5 / 86.8 / 93.2 · + MiniLM-L6 94.3 / 84.9 / 95.0 (~0.2 s per question) · + bge-reranker-base 83.0 / 79.2 / 88.2 (~1.2 s). MiniLM gains G14 and G50 at #1 and loses G43 (it ranks the 2026 fee regulation, which holds the same fees, above the fee provision). Options: ★ Use MiniLM-L6 · Build it, keep it off · Try bge-reranker-v2-m3. One setting turns it off; re-measure whenever the golden set grows. Results: `eval/results/retrieval-2026-12-11-rerank.md`.

## M. Answer graph (2026-12-11)

### D-76 Answer graph scope — Decided: **only the nodes related to the query**
- The graph shown with an answer contains the records and rows the answer used, plus the entities the question names (standard, grade, product, order), and the links between them; no surrounding context. Options offered: ★ answer path + 1 step around (dimmed) · only what the answer used · whole record neighbourhood. The owner's answer: "answer path yes, but i want the displayed graph to only show nodes related to the query".
- Consequence: the record assembler returns, besides the full records for the LLM, the subgraph (nodes, links, why each node is there) that the frontend draws. Search plumbing (Part, Source) never appears.

### D-77 Answer graph placement — Decided: **a separate "Knowledge Graph" tab in the same window, like v2** (amends D-17's "collapsed under the card" for the graph)
- Top navigation as in v2 (Analyze · Knowledge Graph); the graph tab shows the latest answer's graph, with a marker on the tab when a new one is ready. The reasoning steps stay with the answer card (D-17). Options: ★ collapsed under the card · always beside the answer · separate tab.

### D-78 Clicking a node — Decided: **show its data and source** ★
- A read-only side panel: the node's stored values, the PDF and page/clause it came from, and why it is in this answer. Options: ★ data and source · expand neighbours · both.

### D-79 Superseded records — Decided: **a superseded record brings its replacement** (narrow slice of option C, D-74)
- When search returns a superseded order, regulation or standard edition, the assembler also assembles the record that replaces it (following SUPERSEDED_BY to the end of the chain), marked "replaces X, which is superseded". Fixed G16; golden key facts now complete 100% end-to-end (`eval/results/assembly-2026-12-11.md`). Asked as a yes/no after the assembly results; the owner said yes.

## N. Guards (2026-12-11)

### D-80 Injection classifier packaging — Decided: **load ProtectAI's model directly** ★ (implements D-23)
- `protectai/deberta-v3-base-prompt-injection-v2` through the transformers library already installed, after v2's regex check. Same classifier LLM Guard wraps; installing LLM Guard would add 38 packages (spaCy, Presidio, NLTK, Faker…). Options: ★ Same model, loaded directly · Install LLM Guard · Regex only.

## O. Answer step (2026-12-11)

### D-81 Answer model — Decided: **gemini-3.5-flash-lite, escalating to gemini-3.5-flash** ★
- Same chain as intent (D-71, D-25): Flash-Lite first; Flash when the reply fails validation or the verdict fails the fact check after the retry. Measured on the golden set. Options: ★ Flash-Lite → Flash · 3.5 Flash always · Compare both first.

### D-82 Failed claims — Decided: **remove them; retry once if the verdict depends on one** ★ (implements D-26)
- A claim whose cited nodes do not exist in the assembled records, or whose numbers, units or IS/S.O. codes do not match them, is removed and never shown. If the verdict itself fails, Gemini gets one retry with the errors listed; then the safe "couldn't confirm" card. Numbers the user typed are allowed without a citation. Options: ★ Remove + retry on verdict · Show as "unconfirmed" · Reject the whole answer.

## P. Pipeline and API (2026-12-11)

### D-83 Retriever — Decided: **keep the custom retriever; drop neo4j-graphrag** ★ (amends D-15)
- D-15 named LangGraph + `neo4j-graphrag` (VectorCypherRetriever). Retrieval was built custom instead (bge-base vectors in Neo4j's own index, best-part scoring, MiniLM re-ranker, whole-record assembler) and measured (94.3% hit@1; 100% key facts in assembled records). Claude flagged the deviation late. D-15 now reads: LangGraph + the Neo4j Python driver. Options: ★ Keep custom · Switch to neo4j-graphrag · Wrap custom in its interface.

### D-84 API response — Decided: **stream the steps (server-sent events), then the card** ★
- The page shows each step as it finishes (D-17), then the card and the answer graph. Options: ★ Stream · One JSON response · Both endpoints.

### D-85 Rate limit — Decided: **4 questions per minute** ★ (D-29)
- Keeps a laptop demo under the free Gemini per-minute limit even with retries. Options: ★ 4/min · No limit · 10/min.
- Amended 2026-12-11: counted per client (the page's IP), and a refusal carries `Retry-After`.

### D-86 Whole-graph view — Decided: **overview + expand** ★ (extends D-77)
- Before any question the Knowledge Graph tab shows an overview: standards, grades, orders, order entries, rules, amendments and test methods (~340 nodes). The 919 requirement lines load when the user opens a standard or grade. Options: ★ Overview + expand · Everything at once (1,325 nodes) · Standards and orders only (~33).
- Endpoints: `GET /api/graph`, `/api/graph/node?id=`, `/api/graph/expand?id=`.

### D-87 Sessions — Decided: **on the server, in memory** ★ (implements D-19)
- The server gives each conversation a session id and keeps its redacted questions and graph until 24 h without use or a restart; nothing is written to disk. The page no longer sends history: follow-ups get the session's earlier answered questions, already redacted. Options: ★ Server, in memory · Server, saved to disk · Browser only.

### D-88 Session graph — Decided: **merged, tagged by question** ★
- One graph with every node any answer in the session used; each node and edge lists the question numbers it came from, so the page can show all or one question's path. Options: ★ Merged and tagged · Latest question only · Separate graph per question.

### D-89 Docker — Decided: **one container per layer on a private network** ★ (extends D-09)
- Containers: neo4j, loader (runs once: loads the graph if Neo4j is empty, adds the vectors, verifies, exits), backend (the API), and later frontend. Network `friday-bis`; every port binds to 127.0.0.1 so each layer can be debugged alone (Neo4j 7474/7687, API 8000, frontend 5173). The frontend's web server will proxy `/api` to `http://backend:8000`.
- Owner's choices: models download once into a named volume (★, not baked into the image); proxy + debug ports (★); traces in the repo's `traces/` folder (★); auto-load on first start (instead of ★ one-off container).
- Only the Neo4j address comes from the container environment (`FRIDAY_NEO4J_URI`); the key and password are still read only from `.env`, mounted read-only. `data/raw` (watermarked PDFs) is never mounted.

### D-90 Audit fixes (2026-12-11) — Decided: **fix the safety gap and the endpoint problems** ★
- Earlier questions now pass redaction and the injection check (D-27); phone numbers are redacted with spaces, hyphens, +91 or 0. A closed browser tab no longer locks `/api/ask` (each question runs in its own worker thread); keep-alive comments every 10 s; errors never echo the request body; trace ids that do not exist give a plain 404.
- Card: keeps every claim with its node ids; "Why we're sure" maps each line to its first record and carries the source; refusals send an empty graph, not `{}`. Graph: nodes keep their data when met twice, carry a `role` (cited / named / link / context) and a `flagged` mark for data the owner has not confirmed; cited nodes are highlighted; edges get an id and a plain label; reasons no longer show raw scores.
- Live questions' vectors are no longer written to disk.

### D-63 Hallmarking Regulations — Decided: **proceed with the 2021/2022/2026 amendments** ★
- The principal 2018 Regulations stay a known gap. Options: ★ Proceed · Wait · Proceed and add later.

## Q. Frontend (2026-12-11, after the research in `docs/09-frontend-research.md`)

### D-91 Visual style — Decided: **"Standard Sheet"** ★
- Light theme like the inside of a standard or a lab notebook: warm paper `#FBFAF8`, ink `#1C1A17`, hairline rules instead of shadows, 2–4 px radius; IBM Plex Sans (UI) + IBM Plex Mono (identifiers such as IS 1786, cl 5.7, Fe 500D) with Plex Sans Devanagari / Noto fallback; only the verdict sentence in Source Serif 4. Family colours: cement stone, steel blue-steel, gold ochre, laws and orders oxblood (values in `09-frontend-research.md` §3). Options: ★ Standard Sheet · Editorial Reference · Swiss Calm Tool.

### D-92 Accent colour — Decided: **ink black** ★
- Buttons, links and focus use ink; colour is reserved for the four families so nothing competes with them. Options: ★ Ink · Blueprint ink #2F4B5E (close to steel) · Deep green.

### D-93 Starting point — Decided: **fresh build in `~/dev/FRIDAY.bis/frontend`** ★
- The v2-era prototype in the Desktop clone is reference only; nothing is copied. Options: ★ Fresh build · Copy and rework.

### D-94 React Flow version — Decided: **v13** ★ (refines D-34)
- Options: ★ v13 (current, since 2026-11-16) · v12 pinned.

### D-95 First-version scope — Decided: **Analyze, Knowledge Graph, startup screen, session history drawer**
- Not now: graph list view (owner: "I dont want the list view of graph"), developer traces page.
- Extras from the audit list: **removed-claims / not-in-data trust note** and **suggested follow-ups**. Not now: per-sentence citation chips, complaint / verify help.

### D-96 Analyze layout — Decided: **answer column + source panel** ★
- Question box on top, verdict card in a 720 px column, 380 px right panel with the record's details when a source is clicked; earlier answers of the conversation below. Options: ★ Answer + panel · Chat thread.

### D-97 Graph tab views — Decided: **segmented switch** ★
- This answer · Conversation (with All / Q1 / Q2 … chips) · All standards. Defaults to "This answer" once there is one, else "All standards". Options: ★ Switch · Conversation graph only.

### D-98 Frontend serving — Decided: **nginx; frontend waits for a healthy backend**
- `nginx-unprivileged`, SSE block with buffering and gzip off. Compose starts the frontend only after the backend is healthy (owner's choice over ★ start-at-once), so 127.0.0.1:5173 opens 30–90 s after start; the startup screen still covers a 503 / not-ready backend later.

### D-99 Devices — Decided: **desktop only** (owner's choice over ★ desktop-first-usable-on-phone)
- Designed and tested at 1280 and 1440 px wide.

### D-100 Tests — Decided: **Playwright on the Mac host** ★
- Parallel workers against the Docker frontend at 127.0.0.1:5173; baselines are Mac-specific.

### D-101 Analyze hero and colour — Decided: **teal + amber, centred hero** (owner, after seeing the first build; amends D-91, D-92, D-96)
- Owner: "The color scheme looks too bland … there should be a hero section … When we open the page we should just see the hero section that speaks about the project and the ask bar; the details should be below it."
- Opening view: a full-height, centred hero on deep teal `#0F3B3A` with the name **FRIDAY** highlighted, the tagline **"Unravelling BIS"** and "Ask what you want to understand about BIS." No background image (owner's choice over a generated or stock image). The ask bar is a rounded, glass-tinted panel with a round send button and the example questions inside it; it grows with the text instead of scrolling.
- Colours: teal `#0F3B3A` (hero, top bar, primary actions), amber `#E0A526` (send button, highlights), page `#F7F9F8`, text `#12201F`. Family colours in the graph stay as D-91. Options: Steel blue + gold · Cement + terracotta · ★ (chosen) Deep teal + amber.
- Below the hero: how FRIDAY answers, what it covers, and once a question is asked, the steps, the verdict card and the source panel, centred.

### D-102 Analyze as one chat thread (owner, 2026-12-11; amends D-17, D-96, D-101)
- Owner: "when a query is asked, i dont want to show the process of how the answer is retrieved … remove the sources part next to the answer box … in one session multiple questions can be asked and it should be one after the other."
- While answering: the typed question in a bubble and one line "FRIDAY is finding the answer…" with Stop; no pipeline steps, and no "How we checked" list on the card. The live step list of D-17 is dropped from the page (the steps are still in the trace).
- No side source panel: "Why we're sure" stays inside the card as a plain list (document, page, clause).
- After the first question: one thread, oldest first, each question in a bubble above its card; the ask bar is docked at the bottom.
- The FRIDAY logo goes home (the hero) and keeps the conversation, with "Back to your conversation" (★). The hero's line about cement, steel and gold was removed.
- Every click has a ~200 ms fade or slide (★ subtle); off with reduced motion.
- The pending bubble shows the typed words until the answer arrives, then the server's redacted question (owner's choice; relaxes the "never show the raw question" rule while a question is in flight).
- Stop ends the wait in the page and gives the question back; the server still finishes it (backend cancel skipped for now).

## R. Audience (2026-12-11)

### D-103 Who FRIDAY is for — Decided: **all users, not only consumers** (owner's statement; amends the framing of D-02, D-03, D-16 and AGENTS.md rule 5)
- Owner: "Friday is not only a consumer chatbot but its for all users so u dont have to specify."
- READMEs and agent rules describe FRIDAY without naming a target audience. Answers stay plain-language verdict cards (D-16).
- How far it goes was asked as multiple choice. Options: ★ READMEs + AGENTS.md + this decision entry (chosen) · READMEs + AGENTS.md · READMEs only. Earlier entries keep their original wording as a record of what was decided then.
- This decision does not by itself change the data scope (D-02, D-03, D-60). Widening the dataset would be a separate decision.
- Numbered D-103 because D-102 (Analyze as one chat thread) was decided the same day on another branch.

---

## Still to decide (ask the owner)

| ID | Question |
|---|---|
| O-2 | Exact standards per category: scope set by D-35…D-37 and `docs/06-download-list.md`; closes once the owner has downloaded them |
| O-3 | CSV schema: shape approved (D-56…D-59, `docs/08-schema.md`); column details confirmed once IS 1786 is fully extracted |
| O-8 | Gemini LLM model, after the golden-set comparison (embedding chosen: D-70; Gemini embedding re-check pending) |
