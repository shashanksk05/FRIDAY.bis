# FRIDAY frontend

React 19 + TypeScript + Vite 8 + Tailwind CSS v4, React Flow 13 with ELK layout. Design and decisions:
`docs/09-frontend-research.md`, `docs/10-frontend-plan.md`, D-91…D-101 in `docs/01-decisions.md`.

## Run

| What | Command | Where |
|---|---|---|
| In Docker (normal) | `docker compose --env-file .env -f infra/docker-compose.yml up -d --build` (repo root) | http://127.0.0.1:5173 |
| Dev server | `npm run dev` (proxies `/api` to the backend on 127.0.0.1:8000) | http://127.0.0.1:5174 |
| Style guide | open `#/design` on either | every token, card state and node style |

## Layers

| Folder | Layer | Notes |
|---|---|---|
| `src/api/` | network | `types.ts` (every API shape), `client.ts` (GETs), `ask.ts` (POST + SSE; never retries a question) |
| `src/state/` | state | `askMachine.ts` (pure reducer for one question's life), `store.ts` (app store; session id in memory only) |
| `src/graph/` | graph model and views | `model.ts` (families, columns, sizes; no React), `build.ts` (API graph → positioned nodes), `layout.ts` (ELK in a Web Worker), `nodes/`, `GraphCanvas.tsx` |
| `src/components/` | screens | Analyze (hero, steps, verdict card, source panel), Knowledge Graph tab, history drawer, startup screen |
| `src/styles/index.css` | tokens | all colours, type sizes, radii |
| `nginx.conf`, `Dockerfile` | serving | nginx-unprivileged; `/api/ask` unbuffered for server-sent events |

Rules kept in code: only `card.question` (redacted by the server) is ever shown; `original_text` (BIS clause text) is never rendered (D-65); no similarity scores.

## Tests

| Command | What | Time |
|---|---|---|
| `npm test` | unit tests: SSE parsing, ask state machine, graph model, follow-ups (inputs recorded from the real backend) | < 1 s |
| `npm run e2e` | 16 mocked UI states × 2 widths (1440, 1280), 3 parallel workers: behaviour, screenshot baseline, WCAG 2.2 AA (axe) | ~35 s |
| `npm run e2e:live` | 4 real questions through nginx → backend → Gemini; checks steps stream (no buffering), cards, graph, history | ~1.5 min |
| `npm run sweep` | parallel screenshot sweep of every state into `e2e/shots/` (git-ignored) for review | ~20 s |

Run them against the Docker frontend (`BASE=http://127.0.0.1:5174` to use the dev server). Screenshot baselines
are Mac-specific (`e2e/states.spec.ts-snapshots/`); refresh with `npx playwright test --update-snapshots` after an
intended visual change. `e2e/fixtures/` holds responses recorded from the live backend on 2026-12-11.
