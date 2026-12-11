# FRIDAY frontend

The web app for FRIDAY. It has two screens:

- **Analyze:** a hero with the ask bar, then one conversation thread: each question in a bubble above its verdict card, which lists the records behind the answer with document, page and clause. While FRIDAY works, the page shows one "finding the answer" line with a Stop button, and the ask bar docks at the bottom (D-102).
- **Knowledge Graph:** the graph behind the answers, with three views: *This answer* · *Conversation* (with per-question chips) · *All standards*. You can open a standard or grade to load its requirement lines.

A history drawer lists the questions in the current conversation. A startup screen covers the time while the backend is still loading.

**Stack:** React 19 · TypeScript · Vite 8 · Tailwind CSS 4 · React Flow 13 with ELK layout (in a Web Worker) · served by nginx.
**Design and decisions:** [`docs/09-frontend-research.md`](../docs/09-frontend-research.md), [`docs/10-frontend-plan.md`](../docs/10-frontend-plan.md), and D-91…D-101 in [`docs/01-decisions.md`](../docs/01-decisions.md).

## Run

| Mode | Command | Opens at |
|---|---|---|
| Docker (normal) | `docker compose --env-file .env -f infra/docker-compose.yml up -d --build`, from the repo root | <http://127.0.0.1:5173> |
| Dev server | `npm ci`, then `npm run dev` (proxies `/api` to the backend on 127.0.0.1:8000) | <http://127.0.0.1:5174> |
| Style guide | open `#/design` on either | every token, card state and node style |

In Docker the frontend starts only once the backend reports healthy, so the page appears 30–90 seconds after start (D-98).

## Architecture

The code is layered like the backend: network, state, graph model and screens are kept apart, so each can be tested on its own.

| Folder | Layer | Contents |
|---|---|---|
| `src/api/` | Network | `types.ts` (every API shape) · `client.ts` (GETs) · `ask.ts` (POST + server-sent events; never retries a question) |
| `src/state/` | State | `askMachine.ts` (a pure reducer for one question's life) · `store.ts` (app store; the session id lives in memory only) |
| `src/graph/` | Graph model and views | `model.ts` (families, columns, sizes; no React) · `build.ts` (API graph → positioned nodes) · `layout.ts` (ELK in a Web Worker) · `nodes/` · `GraphCanvas.tsx` |
| `src/components/` | Screens | Analyze (hero, thread, verdict card) · Knowledge Graph tab · history drawer · startup screen |
| `src/styles/index.css` | Design tokens | every colour, type size and radius |
| `nginx.conf`, `Dockerfile` | Serving | `nginx-unprivileged`, read-only container; `/api/ask` unbuffered so the answer streams without delay |

### Rules enforced in code

- The only question text ever shown is `card.question`, which the server has already redacted.
- `original_text` (verbatim BIS clause text) is never rendered (D-65).
- No similarity scores or internal ranks appear in the UI.
- Desktop only, designed and tested at 1280 and 1440 px wide (D-99).

## Tests

| Command | What it covers | Time |
|---|---|---|
| `npm test` | Unit tests (Vitest): SSE parsing, the ask state machine, the graph model, follow-ups. Inputs are recorded from the real backend | < 1 s |
| `npm run e2e` | 16 mocked UI states × 2 widths, 3 parallel workers: behaviour, screenshot baselines, WCAG 2.2 AA (axe) | ~35 s |
| `npm run e2e:live` | Real questions, including a follow-up and an off-topic one, through nginx → backend → Gemini: checks unbuffered streaming, the cards, graph and history | ~1.5 min |
| `npm run sweep` | Screenshots of every state into `e2e/shots/` (git-ignored) for visual review | ~20 s |

Tests run against the Docker frontend by default; set `BASE=http://127.0.0.1:5174` to use the dev server.

- **Screenshot baselines** (`e2e/states.spec.ts-snapshots/`) are rendered on macOS, so they will differ on other systems. After an intended visual change, refresh them with `npx playwright test --update-snapshots`.
- **Fixtures** in `e2e/fixtures/` are responses recorded from the live backend on 2026-12-11.
