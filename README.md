# FRIDAY.bis

FRIDAY is a consumer-facing Graph-RAG assistant for **Bureau of Indian Standards (BIS)** topics. A user asks a plain-language question, such as "Can cement be sold without the ISI mark?", "Is Fe 500D better than Fe 500?" or "What does 22K on my gold chain mean?". FRIDAY answers in plain words, shows which standards and orders the answer comes from, and shows *why* it chose them, using a highlighted knowledge-graph path.

This repository is the **clean rebuild (v3)** of an earlier prototype. So far the work covers:

1. An audit of the old system (v2), done by five parallel audits plus manual checks.
2. Research into data sources, frameworks, guardrails, structured output and embeddings.
3. 102 design decisions taken by the project owner, with the reasoning for each.
4. Experiments on retrieval quality using the old data.
5. The v3 system: every pipeline layer, the FastAPI backend, the React frontend and Docker for all of it.

## Running

Needs [Docker](https://docs.docker.com/get-docker/) (Docker Desktop running). For development and tests also Node 24+ and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/shashanksk05/FRIDAY.bis.git && cd FRIDAY.bis
cp .env.example .env            # then fill in GEMINI_API_KEY and NEO4J_PASSWORD (the only secrets; .env is git-ignored)
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
```

Wait 1–2 minutes on a normal start, or up to about 5 minutes the very first time (it downloads ~1 GB of local models and builds the search index), then open <http://127.0.0.1:5173>. Check with `docker ps` (neo4j, backend and frontend should say "healthy") or `curl http://127.0.0.1:8000/api/health`.
Stop: `docker compose --env-file .env -f infra/docker-compose.yml down`. Neo4j Browser: <http://127.0.0.1:7474>.

The graph data is loaded from `data/csv/` on the first start. The BIS PDFs themselves are copyrighted and are not in this repository (`data/raw/` is git-ignored), so rebuilding the CSVs from the PDFs needs the owner's downloads; running FRIDAY does not.

Backend only, without Docker:

```sh
docker compose --env-file .env -f infra/docker-compose.yml up -d --wait neo4j
cd backend
uv sync
uv run python -m friday.config --ping-neo4j   # where settings come from; is Neo4j up?
uv run pytest
```

Every layer runs alone with `uv run python -m friday.<layer>`. Frontend development and tests: see [`frontend/README.md`](frontend/README.md).

### Ask FRIDAY

From `backend/`, with Neo4j up and the graph loaded (`uv run python -m friday.loader load`):

```sh
uv run python -m friday.pipeline "Can cement be sold without the ISI mark?"   # one question, steps + answer card
uv run uvicorn friday.api.app:app --host 127.0.0.1 --port 8000                # the API
```

API (full list and event format at the top of `backend/friday/api/app.py`):

| Endpoint | What it does |
|---|---|
| `POST /api/ask` `{question, session_id?}` | server-sent events: `session`, `step`…, then `card` (or `error`); 4 a minute per client |
| `POST /api/sessions`, `GET`/`DELETE /api/sessions/{id}` | a conversation: its redacted questions and merged graph, tagged by question (in memory, 24 h) |
| `GET /api/graph` | the whole-graph overview (~340 nodes) |
| `GET /api/graph/node?id=` / `/api/graph/expand?id=` | one node's data and source / its neighbours, requirement lines included |
| `GET /api/health`, `/api/traces`, `/api/traces/{id}` | readiness and debug traces |

### Docker

Each layer runs in its own container on the private network `friday-bis` (D-89). From the repo root:

```sh
docker compose --env-file .env -f infra/docker-compose.yml up -d --build   # neo4j, loader (runs once), backend, frontend
docker compose -f infra/docker-compose.yml logs loader                     # what the first-start load did
docker compose -f infra/docker-compose.yml logs -f backend
curl http://127.0.0.1:8000/api/health
```

The first start downloads the local models (~1 GB) into the `models` volume, so the backend takes a few minutes to report healthy. The loader loads the graph only when Neo4j is empty; `docker compose -f infra/docker-compose.yml run --rm loader python -m friday.loader.boot --force` reloads it. Ports: Neo4j 127.0.0.1:7474/7687, API 127.0.0.1:8000, **the page 127.0.0.1:5173**.

### Evaluation

`uv run python -m friday.eval <check|retrieval|intent|assembly|guards|answers>`. Results go to `eval/results/`.

## Start here

| If you are... | Read |
|---|---|
| An AI agent continuing this work | [`AGENTS.md`](AGENTS.md), then [`docs/00-handoff.md`](docs/00-handoff.md) |
| A human catching up | [`docs/00-handoff.md`](docs/00-handoff.md) |

## Repository map

```
backend/
  friday/<layer>/             one package per layer: config, trace, preprocess, loader, retrieval,
                              guards, intent, llm, factcheck, pipeline, api (D-38)
  tests/<layer>/              tests per layer
data/raw/                     the owner's downloaded BIS PDFs (git-ignored: copyrighted)
data/csv/                     the normalised tables (D-06)
eval/                         golden question set and runner (D-21)
infra/docker-compose.yml      Neo4j on 127.0.0.1 (D-09)
.env.example                  copy to .env; the only place settings are read from
AGENTS.md                     how an agent must work with this owner + next steps
CLAUDE.md                     points to AGENTS.md
docs/
  00-handoff.md               status, progress log, open items, next steps
  01-decisions.md             every decision: options offered, choice, reasoning
  02-old-system.md            how FRIDAY v2 works (architecture, query flow)
  03-audit-summary.md         consolidated audit of v2 + findings that drove the decisions
  audit/                      the five full audit reports (data, storage, retrieval, LLM, graph/UI)
  04-research.md              research notes with source links
  05-experiments.md           experiments and their results
  06-download-list.md         official documents to download per category (scoped)
  07-dataset-plan.md          inventory of the upload, gaps, and the 9 dataset steps
experiments/
  README.md                   how to rerun the experiments
  scripts/                    the exact scripts used (they target the v2 code)
  data/                       eval question set and raw outputs
frontend/                     React page + nginx (D-91..D-102), Dockerfile, unit and Playwright tests
```

The old v2 repository is <https://github.com/shashanksk05/FRIDAY>. A snapshot of v2 (including local edits that were never committed there) was kept in `reference/` until commit `6a8555c`; to look at it: `git checkout 6a8555c -- reference/`.
