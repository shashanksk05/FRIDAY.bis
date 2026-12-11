# Audit 2: v2 storage and indexing

> Note (2026-12-12): `reference/friday-v2-snapshot/` was removed from the working tree. Restore with `git checkout 6a8555c -- reference/`.

_Subagent audit, 2026-12-10, read-only. File:line refers to `reference/friday-v2-snapshot/`._

## 1. Neo4j schema
See `docs/02-old-system.md` §6. Current data: 102 records, 587 chunks, 432 parameters, all IDs unique, 17 refs that become placeholder Standard nodes. Vector index `chunk_embedding`, cosine, dimensions from `embedder.dim` (384).

## 2. In-memory fallback vs Neo4j
- With the old `.env`: NEO4J_URI, MONGODB_URI and REDIS_URL were not set, so it ran in memory with files. Under docker-compose, NEO4J_URI defaults to `bolt://neo4j:7687`.
- **HIGH: the two backends score differently.**
  - Neo4j returns (1+cos)/2 (stores.py:148); in-memory returns raw cosine (stores.py:233).
  - With the 0.82 floor (pipeline.py:163), Neo4j effectively accepts cos ≥ 0.64. That includes off-topic questions measured at 0.73–0.81.
  - Fix: `2*score-1`, or a threshold per backend.
- Low: `chunks_for_standard` orders by `c.id` in Neo4j but by build order in memory (stores.py:160 vs 238).
- Low: Neo4j filters by domain after taking the top `max(k*8,40)` hits (stores.py:146), so a domain can come back short.

## 3. Embeddings
- e5 `passage:` and `query:` prefixes are applied correctly (embeddings.py:21,24); vectors are normalised.
- **MED: the 0.82 threshold is weakly justified** (embeddings.py:11-15). It was calibrated on 29 questions against an older 263-record dataset. The gap between relevant (0.83) and unrelated (0.81) is only 0.02.
- Vector cache: 587/587 entries, none stale, file 1.05 MB. Keyed by model name and sha256 of the text, and pruned at startup.
- Low: deleted uploads aren't pruned until the next restart; cache files from old models are never deleted.
- Low/Med: `split_text` splits only on `.` and `;`. Text beyond e5's 512 tokens is silently cut off.

## 4. Reload and ingest
- At startup the server compares a sha256 fingerprint of records + model with the one stored in Neo4j, and does a full re-ingest on a mismatch. This is sound.
- **HIGH:** `python -m backend.ingest` without `--reset` (ingest.py:33-34) only merges and never deletes, **yet writes the new fingerprint**. The server then treats a stale graph as current.
- **MED:** `CREATE VECTOR INDEX IF NOT EXISTS` (stores.py:46) is never dropped, so a change of model dimension breaks indexing.
- Med: about 10 separate transactions; two instances sharing one database keep resetting each other.

## 5. Persistence, cache, security
- Answer cache key: sha256(uploads fingerprint, llm label, normalised question, k, domain). It is skipped when there is history.
- **MED:** `client_id` is the only access check and travels in the URL query string, so it ends up in access logs.
- **HIGH (shared deployments):** uploads and `DELETE /api/documents/{key}` have no authentication; `GET` lists every key.
- Med: rate limits are per `request.client.host`, so everyone behind a proxy shares one bucket.
- Med: docker-compose publishes Neo4j 7474/7687 on all interfaces with the default password `friday-demo-pass`.

## Priorities
Normalise Neo4j scores · make ingest without reset safe · add authentication to upload deletes · recreate the index on a dimension change · move `client_id` into a header.
