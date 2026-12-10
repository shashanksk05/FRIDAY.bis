# Audit summary: FRIDAY v2 (2026-12-10)

Five parallel audits plus manual checks. The full reports are in `docs/audit/`. The key claims were re-checked in code by the lead agent: case-insensitive `_STD_RE`; the number-anywhere `check_answer`; `load_dotenv` with vs without override; chunking that splits on `;`; Neo4j vs in-memory score scales.

## Scorecard

| Part | Rating | Main finding |
|---|---|---|
| Data (102 records, 587 chunks) | 🟡 | 8/8 spot-checked numbers correct, but 58% of chunks are template text, 10 near-empty standards, 38 dangling links |
| Storage | 🔴 | Neo4j and in-memory score on different scales; `ingest` without `--reset` leaves stale data but marks it current |
| Retrieval (31-question set) | 🟡 | hit@1 76%, hit@4 96%; 42% of top-4 slots irrelevant; cross-domain leak (cement QCO for a steel question) |
| Gemini / `.env` | 🟢/🔴 | Key valid and doesn't leak; 9/10 answers correct; **penalty answer wrong** and not caught |
| Graph trace / UI | 🔴 | `[n]` doesn't open source n, reasoning dropped, scores shown as 100%, no direct "governed by" edges |

## Eight findings that shaped the v3 decisions

| # | Finding | Decision that answers it |
|---|---|---|
| 1 | The answer check only tests whether a number appears *anywhere*; wrong pairings pass | D-13, D-26 (claim-level check against node values) |
| 2 | The keyword bonus (+0.8) outweighs meaning (0.02–0.1 spread); template text wins | D-11 (parts → whole record), D-06/D-10 (clean data, no template chunks) |
| 3 | The domain filter exists but is never sent; leak measured | D-14 (intent JSON includes category → filtered Cypher) |
| 4 | Topic gate is weak: `re.I` IS-number regex, named standards skip the floor, LLM classifier fails open | D-24 (local classifier, fail closed), D-23 |
| 5 | Two stores, two score scales | D-08 (Neo4j only) |
| 6 | The chunker splits penalty lists on ";", so s.29(3) is never retrieved | D-11 (whole records go to the LLM) |
| 7 | Reasoning discarded in `api._answer` | D-17, D-28 (trace + steps view) |
| 8 | The extractive fallback is cut mid-word | D-16, D-25 (verdict card, safe fallback card) |

## Smaller issues to avoid in v3
- Silent `GOOGLE_API_KEY` fallback; start-up vs Re-check load `.env` differently.
- Upload delete without authentication (moot: uploads dropped). `client_id` in the URL (moot: history dropped).
- Neo4j on all interfaces with the default password → bind to 127.0.0.1.
- Gemini timeouts of 30s × 3 retries; `finish_reason` ignored.
- Overloaded graph hubs (IS 1786: 94 items) → filter to what was asked.
- Charts that show irrelevant series → chart only the entities in the question.

## Proposed fix phases (written before the owner chose a full rebuild; kept for context)
1. Correctness: claim checks, rebalanced ranking, score normalisation, chunking, QCO only for legal questions, safe ingest, consistent `.env` loading.
2. Demoable reasoning: a `trace` object + a "How FRIDAY got this answer" panel + `[n]` → source, direct graph edges, filtered hubs, per-answer graph.
3. Data and routing: template → metadata, canonical IDs, missing records, domain routing, re-sourcing.
4. Hardening: authentication, ports, timeouts.

The owner then chose a **clean rebuild** (D-30), so these phases are superseded by `01-decisions.md`.
