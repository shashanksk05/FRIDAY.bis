# FRIDAY on Neo4j AuraDB — Live Graph Demo Guide

By default FRIDAY runs Neo4j in a local Docker container. This guide moves the knowledge graph to a free **Neo4j AuraDB** cloud instance, so the nodes, relationships and vector index behind every answer can be shown live in the Aura web console while the chatbot runs alongside. It is the setup to use when presenting FRIDAY to a review panel.

Setup takes about 10 minutes.

---

## What You Get

1. **Cloud-Hosted Knowledge Graph**: Every standard, regulation, limit, test method and text chunk is stored in AuraDB instead of a container on your laptop.
2. **Live Inspection**: The Aura **Query** and **Explore** tabs show the same graph FRIDAY searches, with node properties such as source URL and last verified date.
3. **Vector Index on Display**: The 384-dimension embeddings used for semantic search can be queried and shown next to the graph.
4. **Same App, One Setting**: Only the Neo4j lines in `.env` change; the web interface, pipeline and guardrails stay exactly the same.

---

## Prerequisites

*   A Neo4j Aura account: [https://console.neo4j.io](https://console.neo4j.io)
*   A Gemini API key: [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)
*   Either Docker, or Python 3.12/3.13 with the project dependencies installed (see [README.md](README.md#running-locally-without-docker))

---

## Step 1 — Create the AuraDB Instance

1.  Sign in to [https://console.neo4j.io](https://console.neo4j.io).
2.  Select **New instance** (or **Create instance**).
3.  Choose **AuraDB Free** and give it a clear name, such as `friday-bis`.
4.  Select **Create**. A dialog shows the generated password. Download the credentials file and keep it safe: **the password is shown only once.**
5.  Wait one to two minutes until the instance status is **Running**.

The credentials file contains:

| Variable | Value |
| :--- | :--- |
| `NEO4J_URI` | Starts with `neo4j+s://`, e.g. `neo4j+s://abcd1234.databases.neo4j.io` |
| `NEO4J_USERNAME` | Usually `neo4j` |
| `NEO4J_PASSWORD` | The generated password |
| `NEO4J_DATABASE` | `neo4j`, unless stated otherwise |

Lost the password? Select the instance in the console and choose **Reset password**.

---

## Step 2 — Point FRIDAY at AuraDB

Create a file named `.env` in the project root if it does not exist yet, and add your Gemini key and the AuraDB credentials:

```bash
GEMINI_API_KEY=your-gemini-key

NEO4J_URI=neo4j+s://abcd1234.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-aura-password
NEO4J_DATABASE=neo4j
```

*   **Use `neo4j+s://`**: AuraDB requires encrypted connections, so `bolt://` will fail.
*   **No quotes or spaces**: Do not wrap values in quotation marks or put spaces around `=`.
*   **Keep it private**: `.env` holds secrets and is excluded from Git; never commit it.

---

## Step 3 — Load the Dataset into AuraDB

### Option A: With Docker
```bash
docker compose up --build --no-deps app
```
`--no-deps` starts only the web application and skips the local Neo4j container. FRIDAY reads the AuraDB URI from `.env`, then chunks and embeds the dataset and writes the nodes and vector index to the cloud.

When loading finishes, the log shows a line like:
```
[friday] INFO backend=Neo4j | Connected to Neo4j | llm=Gemini (...) (API key valid and model available.)
```
In the web interface, **Settings → Connection** shows **Neo4j** as the database.

### Option B: Without Docker
```bash
pip install -r requirements.txt
python -m backend.ingest --reset
cd frontend && npm install && npm run build && cd ..   # once, builds the web app
uvicorn backend.api:app --reload
```
`--reset` removes existing FRIDAY nodes and recreates the constraints, vector index and graph, then prints node and relationship counts. Run it again whenever the JSON files in `backend/data/` change.

---

## Step 4 — Queries to Show the Panel

Open [https://console.neo4j.io](https://console.neo4j.io), select the instance, and open the **Query** or **Explore** tab.

### Database Statistics

```cypher
// Node counts by label
MATCH (n) UNWIND labels(n) AS label
RETURN label, count(*) AS nodes ORDER BY nodes DESC;
```

```cypher
// Relationship counts by type
MATCH ()-[r]->()
RETURN type(r) AS relationship, count(*) AS total ORDER BY total DESC;
```

```cypher
// The vector index used for semantic search
SHOW INDEXES YIELD name, type, state, populationPercent
WHERE type = 'VECTOR' RETURN name, type, state, populationPercent;
```

### Visual Graph Queries

```cypher
// A cement standard with its order, scheme, tests and requirements
MATCH p = (s:Standard {id: 'IS 269:2015'})-[:GOVERNED_BY|CERTIFIED_UNDER|LEGAL_BASIS|TESTED_BY|SPECIFIES]->()
RETURN p LIMIT 60;
```

```cypher
// The legal chain: standard -> Scheme-I (ISI Mark) -> BIS Conformity Assessment Regulations, 2018
MATCH p = (:Standard)-[:GOVERNED_BY|CERTIFIED_UNDER]->(:Regulation)-[:ISSUED_UNDER*1..2]->(:Regulation)
RETURN p LIMIT 80;
```

```cypher
// Standards covered by the Cement Quality Control Order
MATCH p = (:Regulation {id: 'Cement Quality Control Order, 2003'})-[:COVERS]->(:Standard)
RETURN p;
```

```cypher
// The Steel Quality Control Order and its connected standards
MATCH p = (:Regulation {id: 'Steel and Steel Products (Quality Control) Order, 2024'})-[:COVERS|ISSUED_UNDER]-(x)
RETURN p LIMIT 40;
```

```cypher
// ISI Mark Scheme-I rules and procedures
MATCH p = (:Regulation {id: 'Scheme-I (ISI Mark)'})-[*1..2]-()
RETURN p LIMIT 60;
```

Click any node in the visualiser to show its properties, including the source URL and last verified date.

### Tabular View of Standards

```cypher
MATCH (s:Standard)
RETURN s.product AS Product, s.id AS `IS number`, s.status AS `Standard status`, s.scheme AS Scheme,
       s.qco AS QCO, s.licence AS Licence, s.marking AS `ISI marking rules`,
       s.source_url AS Source, s.last_verified AS `Last verified`
ORDER BY s.domain, s.id LIMIT 20;
```

### Chunk Embeddings

```cypher
MATCH (s)-[:HAS_CHUNK]->(c:Chunk)
WHERE s.id = 'IS 269:2015'
RETURN c.section AS section, left(c.text, 160) AS preview, size(c.embedding) AS vector_dimensions;
```

This shows that each section is stored as a 384-dimension embedding, used for similarity search before the graph is expanded. Neo4j stores and searches these vectors; FRIDAY also keeps a copy in a local file cache (`backend/cache/vectors/`) only so that a restart does not have to compute them again.

### Uploaded Documents

```cypher
MATCH (s:Standard {domain: 'uploads'})-[r:HAS_CHUNK|REFERS_TO]->(x)
RETURN s, r, x;
```

PDFs added on FRIDAY's **Documents** page appear here as soon as they are uploaded, linked to the official standards they mention, and disappear when deleted. Their `source_type` is *Uploaded document (not verified)*.

---

## Two-Minute Demo Flow

1.  **Ask in FRIDAY**: *"Is it legal to sell cement without the ISI mark?"*
2.  **Show the Answer**: Walk through the plain-language answer and the knowledge graph of the cited standards.
3.  **Prove Where the Data Lives**: In the Aura console, run the node count query.
4.  **Follow the Legal Chain**: Run the standard → Scheme-I → Conformity Assessment Regulations query and click a node to show its source URL.
5.  **Show the Vector Index**: Run the index query and confirm the state is `ONLINE`.
6.  **Ask Again**: *"What does the 2026 steel QCO amendment defer?"* and show how the graph changes for the new answer.

---

## Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| **Settings → Connection** shows "in-memory fallback" | FRIDAY could not connect to AuraDB. | Check `.env`: the URI must use `neo4j+s://` and the password must match exactly, without quotes. Restart the app after editing. |
| `Unable to retrieve routing information` | AuraDB Free instances pause after a period of inactivity. | Sign in to the console, select **Resume**, and wait for **Running**. Do this well before the demo. |
| Connection timeouts | The network blocks port 7687, common on campus Wi-Fi. | Switch to another network, such as a mobile hotspot. |
