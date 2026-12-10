# FRIDAY.bis

FRIDAY is a consumer-facing Graph-RAG assistant for **Bureau of Indian Standards (BIS)** topics. A user asks a plain-language question, such as "Can cement be sold without the ISI mark?", "Is Fe 500D better than Fe 500?" or "What does 22K on my gold chain mean?". FRIDAY answers in plain words, shows which standards and orders the answer comes from, and shows *why* it chose them, using a highlighted knowledge-graph path.

This repository is the **clean rebuild (v3)** of an earlier prototype. **No v3 code has been written yet.** So far the work covers:

1. An audit of the old system (v2), done by five parallel audits plus manual checks.
2. Research into data sources, frameworks, guardrails, structured output and embeddings.
3. 30+ design decisions taken by the project owner, with the reasoning for each.
4. Experiments on retrieval quality using the old data.

## Start here

| If you are... | Read |
|---|---|
| An AI agent continuing this work | [`AGENTS.md`](AGENTS.md), then [`docs/00-handoff.md`](docs/00-handoff.md) |
| A human catching up | [`docs/00-handoff.md`](docs/00-handoff.md) |

## Repository map

```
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
experiments/
  README.md                   how to rerun the experiments
  scripts/                    the exact scripts used (they target the v2 code)
  data/                       eval question set and raw outputs
reference/friday-v2-snapshot/ the v2 code and its 102-record dataset (no secrets), for reference only
```

The old v2 repository is <https://github.com/shashanksk05/FRIDAY>. The snapshot in `reference/` includes local changes that were never committed there.
