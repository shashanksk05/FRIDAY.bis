# FRIDAY.bis

FRIDAY is a consumer-facing Graph-RAG assistant for **Bureau of Indian Standards (BIS)** topics. A user asks a plain-language question, such as "Can cement be sold without the ISI mark?", "Is Fe 500D better than Fe 500?" or "What does 22K on my gold chain mean?". FRIDAY answers in plain words, shows which standards and orders the answer comes from, and shows *why* it chose them, using a highlighted knowledge-graph path.

This repository is the **clean rebuild (v3)** of an earlier prototype. So far the work covers:

1. An audit of the old system (v2), done by five parallel audits plus manual checks.
2. Research into data sources, frameworks, guardrails, structured output and embeddings.
3. 40 design decisions taken by the project owner, with the reasoning for each.
4. Experiments on retrieval quality using the old data.
5. The v3 skeleton: one package per pipeline layer, with the `config` and `trace` layers built, and Neo4j in Docker.

## Running

Needs Docker and [uv](https://docs.astral.sh/uv/).

```sh
cp .env.example .env            # then fill in GEMINI_API_KEY and NEO4J_PASSWORD
docker compose --env-file .env -f infra/docker-compose.yml up -d --wait
cd backend
uv sync
uv run python -m friday.config --ping-neo4j   # where settings come from; is Neo4j up?
uv run pytest
```

Neo4j Browser is at <http://127.0.0.1:7474>. Every layer runs alone with `uv run python -m friday.<layer>`.

### Ask FRIDAY

From `backend/`, with Neo4j up and the graph loaded (`uv run python -m friday.loader load`):

```sh
uv run python -m friday.pipeline "Can cement be sold without the ISI mark?"   # one question, steps + answer card
uv run uvicorn friday.api.app:app --host 127.0.0.1 --port 8000                # the API
```

API: `POST /api/ask` with `{"question": "..."}` streams the steps and then the answer card as server-sent events; `GET /api/health`; `GET /api/traces` and `/api/traces/{id}`. Limit: 4 questions a minute per client.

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
reference/friday-v2-snapshot/ the v2 code and its 102-record dataset (no secrets), for reference only
```

The old v2 repository is <https://github.com/shashanksk05/FRIDAY>. The snapshot in `reference/` includes local changes that were never committed there.
