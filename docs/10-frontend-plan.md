# Frontend plan (for owner approval)

_Draft 2026-12-11. Built on `09-frontend-research.md` and decisions D-16…D-18, D-34, D-65, D-76…D-78, D-84…D-89, D-91…D-100. Nothing is built until the owner approves._

## 1. Screens

The page is one window with a 48 px top bar holding the wordmark "FRIDAY", the two tabs (D-77), History and New conversation.

| Screen | When | What it shows |
|---|---|---|
| **Starting** | `/api/health` not ok, or any 503 | "FRIDAY is getting ready", three status lines (graph database, models, knowledge graph) ticking as they come up, polled every 3 s. Rarely seen because compose waits for a healthy backend (D-98), but covers a backend restart. |
| **Analyze: empty** | No question yet | The question box and one line of limits ("Answers come only from the BIS documents loaded in FRIDAY: cement, TMT and structural steel, gold hallmarking"). Three short groups of example questions (Cement · Steel · Gold, 2 each). A note that Hindi, complaints, penalties and silver aren't covered well yet. |
| **Analyze: working** | After Ask | The question echoed. A step list with all 9 steps drawn at once as queued (Checking your question … Preparing your answer). Each step turns running and then done, with its reasoning line under it. "Step 4 of 9", elapsed time after 10 s, "usually 10–30 seconds", and a Stop button. A **Queued** state ("Another question is being answered, yours is next") appears before step 1. |
| **Analyze: answered** | `card.status = answered` | The verdict card (§3). Steps collapse into "How we checked (9 steps)". The source panel sits on the right. |
| **Analyze: refused / couldn't confirm** | Those statuses | The same card frame with a neutral tag and `message`, a way forward (example questions it *can* answer), and no graph marker. |
| **Analyze: problem** | `error` event, network drop, 413/422 | A short inline message under the question box with "Ask again". The question text stays in the box. |
| **Analyze: rate-limited** | 429 | "You've asked 4 questions this minute. You can ask again in 0:23", with a live countdown from `Retry-After`. The Ask button stays disabled until the countdown ends. |
| **History drawer** | History button | A drawer from the right listing the conversation's questions (redacted `card.question`, numbered, with status tag and verdict line). Clicking one scrolls to its card. "New conversation" calls `POST /api/sessions`. When a `session` event says `new: true` after earlier questions, a notice reads "Your earlier conversation expired, so this is a new one." |
| **Knowledge Graph** | Tab | A segmented switch: This answer · Conversation · All standards (D-97). The tab carries a dot marker when a new answer graph arrives unseen. |

No landing page, settings page, model picker or dark mode.

## 2. Layout grid (desktop only, D-99)

- **Page background** `paper #FBFAF8`. Content sits on `surface #FFF` blocks separated by 1 px `rule #E4E0D9`.
- **Analyze** (D-96), centred at max 1200 px:
  - Left: answer column, max 720 px, prose capped at 68ch.
  - Right: source panel, 380 px, sticky under the top bar. Before anything is clicked it shows "Click a source to see where this comes from".
  - Gap: 32 px.
- **Earlier answers** sit below the current one, newest first, each collapsed to question + verdict + status tag and expandable.
- **Knowledge Graph** is full width and height under the top bar:
  - toolbar row (40 px): switch on the left; question chips when "Conversation" is selected; search box on the right;
  - legend/filter top-left over the canvas;
  - zoom +/−, Fit and Back-to-answer buttons bottom-left;
  - minimap bottom-right (overview and conversation only);
  - node panel 380 px, sliding over the right edge.
- **Spacing:** 4 px base: 4 · 8 · 12 · 16 · 24 · 32 · 48. 8–12 inside components, 16–24 between them, 32–48 between sections.
- **Controls:** 32 px tall. The question box is 44 px (it grows to 3 lines). Radius 4 px on inputs and buttons, 6 px on cards and panels, 2 px on tags.
- **Elevation:** no shadows except for floating layers (drawer, node panel, tooltip, menus), which get one soft shadow plus a 1 px border.

## 3. Verdict card anatomy (D-16)

A ruled block (1 px border, 6 px radius, white) on the paper background:

1. **Header row** (12/16 uppercase, letter-spaced, muted):
   - left: `ANSWER · Q2`;
   - right: status tag (Answered / Can't answer / Couldn't confirm), icon + word.
2. **Verdict:** Source Serif 4, 24/32, ink, max 2–3 lines. The only large, heavy element on the screen.
3. **Explanation** ("Why"): Plex Sans 16/24, one paragraph per sentence, 8 px apart.
4. **What to do:** hidden when empty. A numbered list, 16/24, verb-first.
5. **Trust note:** 13/18, muted. Shows only when either part applies:
   - "FRIDAY removed 1 statement it couldn't confirm against the data."
   - "Not in our data: Fe 600S."
6. **Why we're sure** (summary-list style). One row per `why_sure` entry:
   - columns: title · document (Plex Mono, e.g. `IS 1786:2008`) · page · clause · kind tag;
   - clicking a row opens the record in the source panel;
   - "unconfirmed" marked rows get the dashed hatch badge;
   - nodes cited in `claims` but missing from `why_sure` are added here, so every record used is listed (measured gap, `09` §1).
7. **Footer row:**
   - "See this in the graph →" (switches tab, selects This answer);
   - "How we checked (9 steps) ▸" (expands the reasoning lines; one level only);
   - suggested follow-ups: up to 3 small text buttons (§6).

Never shown: raw scores, `original_text` (D-65), the raw question (only `card.question`).

## 4. Font hierarchy

| Role | Font | Size/line | Weight | Use |
|---|---|---|---|---|
| Verdict | Source Serif 4 | 24/32 | 600 | The verdict sentence only |
| Page/section title | Plex Sans | 20/28 | 600 | Panel titles, empty-state heading |
| Answer prose | Plex Sans | 16/24 | 400 | Explanation, what to do, question box |
| UI body | Plex Sans | 14/20 | 400/500 | Buttons, tabs, lists, panels |
| Dense / meta | Plex Sans | 13/18 | 400 | Step lines, source rows, graph labels |
| Label / kicker | Plex Sans | 12/16 | 500, +0.04em, caps | Card header, field labels |
| Identifier | Plex Mono | 13/18 (12 in graph) | 500 | `IS 1786:2008`, `cl 5.7`, `Fe 500D`, values with units |

- Numerals: `tabular-nums lining-nums`.
- Units: a thin non-breaking space before them (`500 MPa`).
- Fonts are self-hosted with @fontsource, Latin and Devanagari subsets.

## 5. How colour is used

| Role | Colour | Rule |
|---|---|---|
| Paper | `#FBFAF8` | Background, about 60% of the screen |
| Surface | `#FFFFFF` | Cards, panels |
| Ink | `#1C1A17` | Text, primary button fill, focus ring (2 px + 2 px offset), active tab underline (D-92) |
| Muted | `#5F5A53` | Secondary text |
| Rule | `#E4E0D9` | Hairlines (decorative) |
| Control border | `#8A8178` | Inputs, secondary buttons (3:1 or more) |
| Families | cement / steel / gold / laws (fill · border · solid · text in `09` §3) | **Only** for graph nodes, the family dot on source rows, and kind tags. Never on buttons or text links |
| Status tags | neutral: ink text on `#F1EEE9`, with icon | Answered ✓, Can't answer ⊘, Couldn't confirm ?. No red or green |
| Unconfirmed | dashed ink border + 8% hatch + "UNCONFIRMED" | No hue |

**How each node's family is worked out:** Standards have `data.category`. Every other node inherits it from the nearest Standard through the graph edges. Regulation, RegulationItem and Provision nodes are "Laws & orders"; a RegulationItem that hangs off a Standard keeps the law family but gets a small dot in its standard's family colour.

## 6. Knowledge Graph

One visual grammar in every view:

- **x position = type column:** Regulation → Provision / Entry / Amendment → Standard → Grade → Requirement → TestMethod.
- **Hue = family.**
- **Shape + Plex Mono label = type.** Standard is the large 220×64 block with the IS number. Grade is a pill. Requirement is a 2-line small block (metric + limit). Test is a small block with a beaker icon. Amendment has a folded corner. Regulation has a seal icon. Provision has a § glyph. Entry has a list glyph.
- **Border and opacity = role:**
  - named: 3 px ink ring;
  - cited: 2 px family solid;
  - link: 1 px;
  - context: 55% opacity, label on hover.
- **Edges:** thin grey, labels shown only on the highlighted path, on hover or at zoom ≥ 1. "replaced by" is dashed. "postpones" is dash-dot with "valid 2024-01-01 → 2024-06-30". No animated edges.

| View | Data | Layout |
|---|---|---|
| **This answer** | `card.graph` | ELK layered, left-to-right with fixed type columns, run in a Web Worker. Fit with padding. Looks deliberate even at 3 nodes. Refused or empty: a short empty state. |
| **Conversation** | `GET /api/sessions/{id}` after each card | Same columns; nodes already drawn stay put, new ones are placed around them. Chips: All · Q1 · Q2 …; picking Qn fades the rest to 20% (fade, never hide). A small "1·2" question badge on each node. |
| **All standards** | `GET /api/graph` (cached for the session) | Four family regions (Cement · Steel · Gold · Laws & orders), layered inside, laid out once and cached. Semantic zoom: below 0.5 dots and hub labels only, above 1.0 full labels. `+N` badge from `hidden_children`; clicking it calls `/api/graph/expand`. |
| **Expanded standard** (inside All standards) | `/api/graph/expand?id=` | Grades become group boxes. Requirements are grouped by `data.group` into compact list cards ("Mechanical · 18 rules"). A row turns into a real node only when clicked. Already-placed nodes don't move. 300 ms grow-in animation, off with reduced motion. |

Interaction:
- **Hover:** keeps the node and its neighbours and fades the rest.
- **Click:** opens the node panel with:
  - type + family tag and title;
  - "Why it's here" (`why[]`);
  - stored values as a key–value list, with `original_text` dropped and units formatted;
  - source (file · page · clause · table);
  - neighbour counts (`neighbours`);
  - "Unconfirmed" badge if flagged.

  The panel loads full data from `/api/graph/node`.
- **Legend** doubles as a filter (family and type toggles).
- **Search** over titles and IS numbers focuses a node.
- **Keyboard:** Tab through nodes, Enter opens the panel, Esc closes it. Nodes aren't draggable. Every action has a button, so nothing needs dragging (WCAG 2.5.7).

**Suggested follow-ups (D-95):** built in the page from the answer graph's nodes, never by the LLM. Examples:
- a cited grade suggests "What about {sibling grade}?" (from the same standard's grades in the overview);
- a standard suggests "Which order makes {IS} compulsory?" when it has an entry edge;
- a cited requirement suggests "How is {metric} tested?" when it has a test edge.

At most 3; omitted when nothing fits.

## 7. Code layout (each layer runnable and inspectable alone)

```
frontend/
  Dockerfile  nginx.conf  package.json (exact versions)  vite.config.ts  index.html
  src/
    api/          types.ts (every API shape), client.ts (GET helpers), ask.ts (POST + SSE parser, no auto-retry)
    state/        askMachine.ts (useReducer: idle→queued→streaming→answered|refused|couldnt_confirm|error|rate_limited|not_ready),
                  session.ts (session id in memory only, questions from the server), graphStore.ts (zustand: hover/selection/filter)
    graph/        family.ts (derive families), encode.ts (node/edge style rules), layout.worker.ts (ELK), views/*.tsx, nodes/*.tsx
    components/   TopBar, AskBox, StepList, VerdictCard, WhySure, TrustNote, FollowUps, SourcePanel, NodePanel, HistoryDrawer, StartingScreen, ui/ (shadcn, restyled)
    styles/       tokens.css (all colours, type, spacing as CSS variables; Tailwind v4 @theme)
    app/          App.tsx (hash tabs #/analyze, #/graph)
  e2e/            fixtures/ (real recorded card, overview, expand JSON), mocks.ts (SSE stub), *.spec.ts, sweep.ts
```

- No storage of the raw question: the box is cleared after sending, and history shows `card.question`.
- The session id lives in memory (a page reload starts a new conversation).
- A **design page**, `#/design`, built first: every token, the type scale, colour swatches with contrast, every card state and every node style with fixture data. It is the visual spec you review before the real screens are wired. It stays in the build as a living style guide, behind a hidden URL.

## 8. Docker (D-89, D-98)

- `frontend/Dockerfile`: node 24 build stage, then `nginxinc/nginx-unprivileged` serving `dist/` on 8080, with a healthcheck on `/healthz`.
- `nginx.conf`:
  - `location = /api/ask`: `proxy_buffering off`, `proxy_cache off`, `gzip off`, HTTP/1.1, `Connection ""`, read timeout 300 s;
  - `/api/`: proxied to `http://backend:8000`;
  - SPA fallback, `index.html` no-cache, `/assets/` immutable.
- `infra/docker-compose.yml` gets a `frontend` service:
  - port `127.0.0.1:5173:8080`;
  - network `friday`;
  - `depends_on: backend: service_healthy`;
  - `read_only` with tmpfs for nginx.
- CORS isn't needed: same origin through the proxy.
- Check SSE streams through every hop with `curl -N` against 127.0.0.1:5173 before any UI test.

## 9. Testing (D-100)

- **Unit (Vitest):** SSE parser on recorded streams (split chunks, keep-alives, last event without a blank line); the ask state machine; family derivation; follow-up builder; `original_text` never rendered.
- **Playwright on the Mac host**, `fullyParallel`, 3 workers, viewports 1440×900 and 1280×800:
  - *Mocked states* (deterministic, parallel; fixtures are recorded from the real backend):
    - empty;
    - queued;
    - steps 1/4/9;
    - answered with what-to-do, answered without it;
    - trust note;
    - refused;
    - couldn't confirm;
    - error;
    - 429 countdown (frozen clock);
    - 503 starting;
    - history drawer;
    - source panel;
    - each graph view;
    - expanded IS 1786;
    - node panel;
    - question filter.

    Each state gets a `toHaveScreenshot` and an axe WCAG 2.2 AA check.
  - *Live end-to-end* (1 worker, opt-in, against the Docker stack, about 4 real questions, keeping under the 4-per-minute limit):
    - cement, steel and gold questions;
    - a follow-up in the same session;
    - an off-topic one (refused).

    They check structure, never pixels: the steps arrive live (not all at once, proving no buffering), a card appears, the graph tab marker shows, and the conversation graph has Q1 and Q2 tags.
- **Screenshot sweep script:** one Chromium, contexts in parallel (`Promise.all`, capped at 3), about 30 full-page shots into `frontend/e2e/shots/` (git-ignored). I review every one, fix what looks wrong, and repeat until clean.

## 10. Build order (each step checked before the next)

1. Scaffold (Vite, Tailwind v4, shadcn restyled, fonts, tokens) → **`#/design` style-guide page** → screenshots for owner review.
2. API layer + ask state machine + unit tests.
3. Analyze screens (all states) with mocked SSE.
4. Graph: family derivation, node components, ELK worker, the three views, node panel.
5. History drawer, session handling, follow-ups, trust note, starting screen.
6. Docker image + compose service + `curl -N` SSE check through nginx.
7. Playwright: mocked-state screenshots + axe, then live end-to-end, then the parallel sweep; fix and re-run.
8. Update `00-handoff.md`; commit only with the owner's go-ahead (public repo, no `.env`).
