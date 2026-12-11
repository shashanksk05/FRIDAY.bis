# FRIDAY.bis

**Unravelling BIS.** FRIDAY is a Graph-RAG assistant for **Bureau of Indian Standards (BIS)** standards, laws and Quality Control Orders. You ask a question in plain English. FRIDAY answers from a hand-built knowledge graph of official BIS documents, cites the document, page and clause behind every fact, and shows the graph path it took to get there.

> "Can cement be sold without the ISI mark?" · "Is Fe 500D better than Fe 550D?" · "Is hallmarking compulsory for 1 gram earrings?"

![The Analyze screen: a verdict, the reasons, the cited records with page and clause, and suggested follow-ups](frontend/e2e/states.spec.ts-snapshots/answered-desktop-1440-darwin.png)

## Why FRIDAY

BIS documents are precise but hard to use. A single answer can depend on a standard, its amendments, a Quality Control Order and a later order that defers it. FRIDAY is built so that every answer can be checked:

- **Grounded in official sources only.** Every value comes from a BIS standard, amendment, Gazette order or BIS publication, and keeps its source URL, page and clause (D-04).
- **Whole records, not fragments.** Search runs on small pieces, but the answer step receives the complete record (every row, grade, amendment and superseding order), so no limit is lost to chunking (D-11, D-79).
- **Every claim is checked.** Each claim in an answer cites graph nodes. Numbers, units, dates and IS / S.O. codes are compared with the stored values. Claims that don't match are removed, and if the verdict itself fails, FRIDAY says it couldn't confirm an answer instead of guessing (D-26, D-82).
- **Reasoning you can see.** Every answer lists the records behind it with document, page and clause, and the Knowledge Graph tab draws only the nodes the answer used. Each pipeline step also leaves a plain-language line in the request's trace (D-76, D-102).
- **Layered and debuggable.** Data, preprocessing, every backend layer and the frontend run and can be inspected on their own. Every request leaves a JSON trace (D-28, D-38).

## Coverage

| Area | What is in the graph |
|---|---|
| **Cement** | OPC, PPC, slag, white, composite and LC3 cement: strength, setting time, fineness, bag markings, the IS 4031 test methods, and the Cement QCO |
| **Steel** | TMT bars (IS 1786, Fe 415 to Fe 700) and structural steel (IS 2062): strength, elongation, chemistry, and the Steel QCOs with their deferrals |
| **Gold** | Hallmarking: karats and fineness (IS 1417), HUID, which articles must be hallmarked, fees, old-gold testing and compensation |
| **BIS law** | The BIS Act 2016, BIS Rules 2018 and Hallmarking Regulation amendments: certification, penalties, compensation |

In total: **17 standards, 38 grades, 919 requirement lines, 16 laws and orders, and 70 rules**, with about 1,325 nodes. English only (D-12). FRIDAY is a local demo built from public BIS documents. It is not an official BIS service and can't verify a licence or HUID number.

## How it works

```mermaid
flowchart LR
    Q([Question]) --> G[Guards<br/>PII redaction · injection · topic]
    G -->|refused| R([Refusal card])
    G --> I[Intent<br/>Gemini, JSON schema]
    I -->|out of scope| R
    I --> RS[Resolve<br/>names to graph ids]
    RS --> S[Search<br/>bge-base vectors + MiniLM re-ranker]
    S --> T[Templates<br/>fixed Cypher per intent]
    T --> A[Assemble<br/>whole records + answer subgraph]
    A --> L[Answer<br/>Gemini 3.5 Flash-Lite]
    L --> F{Fact check<br/>against stored values}
    F -->|pass| C([Verdict card + graph])
    F -->|fail: retry, then Flash| L
    F -->|still failing| X([Couldn't confirm])
```

1. **Guards** normalise the question, redact personal data (Aadhaar, PAN, GSTIN, phone, email) and block prompt injection with regex plus ProtectAI's DeBERTa classifier, all locally. A topic classifier turns away questions that aren't about BIS, and fails closed (D-23, D-24, D-80).
2. **Intent** asks Gemini for a small, validated JSON object: what kind of question it is (compliance, limit, compare, explain, verify, remedy…), the category, and the entities named (D-14, D-25).
3. **Resolve, search and templates** map names like "Fe 500D" or "22K" to graph ids, run vector search over the record parts with a cross-encoder re-ranker, and add fixed Cypher lookups chosen by the intent (D-11, D-74, D-75).
4. **Assemble** fetches each hit as a complete record, follows `SUPERSEDED_BY` chains to the current version, and builds the subgraph the page draws (D-76, D-79).
5. **Answer and fact check** generate claims that cite node ids, verify each one, retry once, escalate to a stronger model if needed, and otherwise fall back to a safe card (D-81, D-82).

The pipeline is a LangGraph state graph (`backend/friday/pipeline/graph.py`). The API streams each step as server-sent events, then sends the card (D-84). The page shows a single "finding the answer" line while it waits, then adds the card to the conversation thread (D-102).

## Measured, not assumed

Every model and threshold was chosen against a golden set of 59 questions with expected records and key facts (`eval/golden.json`, D-21, D-22). Results from 2026-12-11:

| Stage | Result | Report |
|---|---|---|
| Retrieval (bge-base + MiniLM re-ranker) | **94.3 % hit@1**, MRR 95.0 | [`retrieval…-rerank.md`](eval/results/retrieval-2026-12-11-rerank.md) |
| Record assembly | **100 %** of key facts present end-to-end | [`assembly…md`](eval/results/assembly-2026-12-11.md) |
| Intent (Gemini 3.5 Flash-Lite) | **100 %** valid JSON, 98.2 % category, 84.2 % intent | [`intent…md`](eval/results/intent-2026-12-11.md) |
| Guards | **0 of 60** legitimate questions refused | [`guards…md`](eval/results/guards-2026-12-11.md) |
| Answers | 100 % answered, 4 / 4 out-of-scope refused, 86.8 % of key facts complete | [`answers…md`](eval/results/answers-2026-12-11.md) |

Known weak spots are tracked in [`docs/00-handoff.md`](docs/00-handoff.md) § 4.

## Quick start

You need Docker and a Gemini API key.

```sh
cp .env.example .env     # fill in GEMINI_API_KEY and NEO4J_PASSWORD (8+ characters)
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
```

On Windows PowerShell, use `Copy-Item .env.example .env` for the first line.

Then open **<http://127.0.0.1:5173>**. On the first start the backend downloads its local models (~1 GB) and the loader fills the graph, so the page appears after a few minutes. Later starts take 30–90 seconds.

| Service | Address | Role |
|---|---|---|
| `frontend` | <http://127.0.0.1:5173> | nginx serving the React app; proxies `/api` to the backend |
| `backend` | <http://127.0.0.1:8000> | FastAPI app (`friday.api`) |
| `loader` | — | runs once: loads the graph if Neo4j is empty, adds search vectors, verifies, exits |
| `neo4j` | <http://127.0.0.1:7474> (Browser), `bolt://127.0.0.1:7687` | the knowledge graph |

Every port binds to `127.0.0.1` only. FRIDAY reads its settings from `.env` only, never from the shell environment, and never logs the key.

<details>
<summary>Useful Docker commands</summary>

```sh
docker compose -f infra/docker-compose.yml logs loader          # what the first-start load did
docker compose -f infra/docker-compose.yml logs -f backend
curl http://127.0.0.1:8000/api/health
docker compose -f infra/docker-compose.yml run --rm loader python -m friday.loader.boot --force   # reload the graph
```

</details>

## Developing

The backend uses [uv](https://docs.astral.sh/uv/) and Python 3.12+. The frontend uses Node and npm (see [`frontend/README.md`](frontend/README.md)).

```sh
docker compose --env-file .env -f infra/docker-compose.yml up -d --wait neo4j
cd backend
uv sync
uv run python -m friday.config --ping-neo4j        # where each setting came from; is Neo4j up?
uv run python -m friday.loader load                # validate the CSVs, wipe and reload the graph
uv run pytest
```

**Ask from the command line.** This prints every step and the final card:

```sh
uv run python -m friday.pipeline "Can cement be sold without the ISI mark?"
uv run uvicorn friday.api.app:app --host 127.0.0.1 --port 8000   # the API on its own
```

**Run any layer alone.** Each package is a CLI: `uv run python -m friday.<layer>`, for `config`, `trace`, `preprocess`, `loader`, `retrieval`, `guards`, `intent`, `llm`, `factcheck`, `pipeline`, `eval`.

**Evaluate.** `uv run python -m friday.eval <check|retrieval|intent|assembly|guards|answers>` writes a report to `eval/results/`.

**Inspect a request.** `uv run python -m friday.trace list`, then `show <id>`, or `GET /api/traces`.

### API

The full contract and event format are documented at the top of [`backend/friday/api/app.py`](backend/friday/api/app.py).

| Endpoint | Purpose |
|---|---|
| `POST /api/ask` `{question, session_id?}` | Server-sent events: `session`, `queued`?, `step`…, then `card` or `error`. 4 questions a minute per client (D-85) |
| `POST /api/sessions` · `GET` / `DELETE /api/sessions/{id}` | A conversation: its redacted questions and merged graph, tagged by question. In memory, 24 h idle (D-87, D-88) |
| `GET /api/graph` | Whole-graph overview (~340 nodes) (D-86) |
| `GET /api/graph/node?id=` · `/api/graph/expand?id=` | One node's data and source · its neighbours, requirement lines included |
| `GET /api/health` · `/api/traces` · `/api/traces/{id}` | Readiness and debug traces |

## Stack

| Layer | Technology |
|---|---|
| Graph | Neo4j 5.26 Community, with its native vector index |
| Pipeline | Python, LangGraph, Neo4j Python driver |
| Models | Gemini 3.5 Flash-Lite → Flash (`google-genai`); local bge-base embeddings, MiniLM re-ranker, ProtectAI DeBERTa injection classifier |
| API | FastAPI with server-sent events |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS 4, React Flow 13 + ELK |
| Tests | pytest · Vitest · Playwright with axe (WCAG 2.2 AA) |
| Runtime | Docker Compose: one container per layer on a private network (D-89) |

## Repository map

```
backend/
  friday/<layer>/             one package per layer: config, trace, preprocess, loader, retrieval,
                              guards, intent, llm, factcheck, pipeline, api, eval (D-38)
  tests/<layer>/              tests per layer
frontend/                     React app, nginx container, unit and Playwright tests
data/
  raw/                        the downloaded BIS PDFs (git-ignored: copyrighted); manifest.csv is tracked
  transcribe/                 scripts that turn each document into CSV rows
  csv/<document>/             the normalised tables, one folder per source document (D-06)
  review/                     rows flagged for the owner to confirm
eval/                         golden question set, review notes and dated results (D-21)
infra/docker-compose.yml      neo4j, loader, backend, frontend (D-89)
.env.example                  copy to .env; the only place settings are read from
AGENTS.md                     how agents must work on this repo, and where to pick up
docs/
  00-handoff.md               status, progress log, open items, next steps
  01-decisions.md             every decision: options offered, choice, reasoning
  02-old-system.md            how FRIDAY v2 worked
  03-audit-summary.md         consolidated audit of v2 (full reports in audit/)
  04-research.md              research notes with source links
  05-experiments.md           retrieval and embedding experiments
  06-download-list.md         official documents per category
  07-dataset-plan.md          dataset inventory, gaps and steps
  08-schema.md                CSV and graph schema
  09-frontend-research.md     frontend research
  10-frontend-plan.md         frontend plan
experiments/                  the scripts behind docs/05-experiments.md (they target v2)
reference/friday-v2-snapshot/ the v2 code and data, for reference only
```

## Project history

This repository is the clean rebuild (v3) of an earlier prototype, [FRIDAY v2](https://github.com/shashanksk05/FRIDAY), whose answers were hard to read and whose reasoning was hard to show. The rebuild started from five audits of v2, research into sources, frameworks, guardrails and embeddings, and more than 100 recorded design decisions. Start with:

| If you are… | Read |
|---|---|
| New to the project | this README, then [`docs/00-handoff.md`](docs/00-handoff.md) |
| Curious why something is the way it is | [`docs/01-decisions.md`](docs/01-decisions.md) |
| An AI agent continuing the work | [`AGENTS.md`](AGENTS.md) |

## Data and licensing

BIS standards are copyrighted. The PDFs stay out of the repository (`data/raw/` is git-ignored). Only the extracted values the app needs are tracked, each with its source and clause. Always confirm important decisions against the official text on [bis.gov.in](https://www.bis.gov.in) or the BIS Care app.
