# Frontend research: UX theory, visual system, graph views, engineering

_Researched 2026-12-11 by four parallel research agents (Claude Code). Input to the frontend decision round. Nothing here is decided until it appears in `01-decisions.md`._

Settled decisions this research works inside: D-16 (verdict card), D-17 (steps + highlighted graph), D-18 (React + TS + shadcn/ui + Tailwind), D-34 (React Flow), D-65 (no BIS clause text in public view), D-76…D-78, D-84…D-89.

## 1. Facts measured against the live backend (2026-12-11)

- `GET /api/graph`: 344 nodes, 392 edges. Only the 17 Standards carry `data.category`; every other node's family must be derived through edges (grade → standard, entry → order, …).
- Edge labels in the overview: entry of 163, contains rule 70, postpones 60, has grade 38, amends 24, uses test 11, made compulsory by 10, adds grade 7, changed by 5, replaced by 3, requires standard 1.
- `GET /api/graph/expand?id=std:IS-1786-2008`: 230 nodes (209 Requirement), 297 edges. Requirements carry `data.group` (e.g. `mechanical`), `metric_label`, `value`, `unit`, `limit_type`, `condition` → natural grouping keys. They also carry `original_text` (must stay hidden, D-65).
- Longest overview title: 80 characters → node labels must truncate.
- A live `POST /api/ask` ("minimum yield strength of Fe 500D"): `session` at 0 s, first `step` at 7 s, `card` at ~20 s. Answer graph: **3 nodes, 2 edges**. Graph sizes range from 0 (refused) to dozens → every graph view must look right with 3 nodes.
- In that card `why_sure` listed only the standard; the cited requirement appeared only in `claims[].node_ids`. Citation chips must come from `claims`, not only from `why_sure`.

## 2. UX theory → rules for FRIDAY

Sources: lawsofux.com, NN/g (heuristics, response times, progress indicators, progressive disclosure, empty states, error messages, explainable AI), GOV.UK Design System, Shape of AI patterns, Perplexity/Elicit/Consensus/Kagi write-ups, WCAG 2.2, MDN live regions. Full URL list at the end.

Key findings:
- **Citations raise trust even when wrong** (NN/g; arXiv 2501.01303: random citations still raised trust; checking them lowered it). FRIDAY's citations are real, so the job is to make checking cheap, not decorative.
- **NN/g warns that LLM "reasoning" displays are often post-hoc.** FRIDAY's steps are real pipeline operations → label them "How we checked", neutral wording, not "thinking".
- **Response-time limits** 0.1 s / 1 s / 10 s. FRIDAY's 8–40 s is far past 10 s → needs determinate progress (step n of 9), elapsed time, an estimate ("usually 10–30 s"), and a Stop button. Doherty threshold: the screen must react within 400 ms (echo the question, show the step list).
- **Progressive disclosure: max two levels.** Level 1: verdict, explanation, what to do, sources. Level 2: reasoning steps. Never hide "What to do" or sources.
- **GOV.UK patterns that map directly**: Panel (only for the one main outcome → the verdict), Summary list (→ "Why we're sure"), Details (→ reasoning), Tag (status, adjectives, never colour alone), Inset text, Task list (→ live steps), Phase banner (→ "Demo: answers come from a limited set of documents"). Plain language at reading age 9.
- **Non-answers are content, not errors**: refused / couldn't confirm / not in data use the same card frame with a neutral tag and a way forward. Real failures (network, 5xx) are separate, inline, with Retry and the question kept.
- **Accessibility (WCAG 2.2 AA)**: 4.5:1 text, 3:1 UI and graph marks; never colour alone; 24×24 px targets; focus never hidden by sticky bars; graph actions available without dragging (2.5.7); `prefers-reduced-motion`; one polite `role="status"` region announcing step changes and "Answer ready", not streamed fragments.

Top rules: (1) the verdict is the only loud element; (2) one card frame for every outcome; (3) every sentence carries a descriptive citation chip (IS 1786 · p 6 · cl 5.7) right next to it; (4) checking a citation is one hover/click; (5) react within 400 ms with the full step list pre-drawn; (6) step states queued/running/done/retried, never backwards; (7) past 10 s show elapsed time + Stop; (8) steps collapse to one line when the card lands; (9) "What to do" last, verb-first; (10) buyer language (sariya, ISI mark, HUID, 22K); (11) limits shown near the input, not in a footer; (12) every non-answer has a next step; (13) graph tab speaks the same names and colours as the card; (14) a list alternative for the graph; (15) accessibility by default.

**Conflict with D-65:** several sources recommend showing the verbatim clause quote behind each citation. D-65 forbids BIS clause text in public view → chips show document, page and clause number only.

## 3. Visual system

**AI-slop tells to avoid:** purple/indigo gradients, Inter/Geist/Space Grotesk everywhere, glassmorphism, centred hero + three feature cards, rounded cards with shadows everywhere, cards in cards, sparkle/emoji "AI" icons, pill badges everywhere, gradient text, every button primary, bounce easing, untouched shadcn zinc defaults, monospace "for vibes".

**Styles evaluated:** Swiss/International, editorial/newspaper, technical manual/engineering sheet, utilitarian/brutalist-lite, Dieter Rams principles, Material 3, Apple HIG, IBM Carbon, GitHub Primer, shadcn defaults, Stripe, Linear, Vercel Geist.

**Three candidate directions:**

| | A. Standard Sheet (recommended by research) | B. Editorial Reference | C. Swiss Calm Tool |
|---|---|---|---|
| Idea | Lab notebook meets an engineering drawing / a standard's own sheet | Well-edited newspaper explainer, Tufte side-notes | Strict grid, quiet, legibility first |
| Type | IBM Plex Sans + Plex Mono for identifiers; verdict sentence in Source Serif 4; Plex Sans Devanagari / Noto fallback | Source Serif 4 (opsz) prose + Source Sans 3 UI + JetBrains Mono | Atkinson Hyperlegible Next + Mono |
| Shape | 2–4 px radius, hairline rules, no card shadows, ruled "title block" on the card | 0–2 px, column rules, uppercase kickers, pull-quote verdict | 4 px radius, 12-col asymmetric grid |
| Density | High | Medium | Medium-high |
| Risk | Mono overuse; Carbon look-alike | Slower feel; graph needs another texture | Can slide into generic SaaS |

**Type ramp:** 12/16 labels · 13/18 dense/meta/graph · 14/20 UI body · 16/24 answer prose · 20/28 section · 24/32 page · 32/40 rare display. Prose max 68ch. `tabular-nums lining-nums` for values; thin non-breaking space before units.

**Palette (computed, WCAG and colour-blind checked):**

| Token | Hex | Use |
|---|---|---|
| paper | `#FBFAF8` | app background (warm, not pure white) |
| surface | `#FFFFFF` | panels, cards |
| rule | `#E4E0D9` | hairlines (decorative) |
| control border | `#8A8178` | 3.8:1, interactive borders |
| muted text | `#5F5A53` | 6.6:1 |
| ink | `#1C1A17` | 16.6:1 |
| accent | `#2F4B5E` | links, focus, primary action (blueprint ink) |

| Family | Fill | Border | Solid | Text on fill |
|---|---|---|---|---|
| Cement (stone) | `#F1EEE9` | `#8A8178` | `#78716A` | `#4E4842` |
| Steel (blue-steel) | `#E7EEF5` | `#5A7FA6` | `#3C6590` | `#264B70` |
| Gold (ochre) | `#FAF0D7` | `#B07D12` | `#9A6B00` | `#704C00` |
| Laws & orders (oxblood) | `#F7E7E8` | `#A4434F` | `#8E2A37` | `#7A1F2C` |

All solid pairs ≥ 0.08 ΔE (OKLab) under deuteranopia and protanopia; still add a redundant shape or glyph per type. "Unconfirmed" (flagged) uses no hue: dashed ink border + light 45° hatch + "UNCONFIRMED" label. Status tags (answered / refused / couldn't confirm / not in data) are icon + word, neutral tones. No tricolour, no emblem or ISI/hallmark shapes, no navy crest bar.

Open point: accent `#2F4B5E` sits near steel blue; an ink or oxblood-free alternative may be needed so buttons don't read as "steel".

**Layout:** 4 px base, 8 px rhythm; 48 px top bar with underline tabs (no pills); side panel 380 px (320–480), bottom sheet below 1024 px; answer column max 720 px; controls 32 px, primary input 40 px; borders over shadows, one restrained shadow only for floating layers; radius 0/2/4/6.

## 4. Graph views

Theory: Shneiderman (overview → zoom/filter → details on demand, plus relate/history), van Ham & Perer "Search, Show Context, Expand on Demand" (FRIDAY's roles cited/named/link/context are a degree-of-interest scale), focus+context and semantic zoom, Munzner channel ranking (region > hue > shape for categories; size/opacity for ordered), Cambridge Intelligence on hairballs and starbursts (combos, expand on demand), yFiles (incremental layout when expanding), Kumu Showcase (fade, don't hide), Neo4j Bloom (type → style map, legend as filter), Connected Papers (graph + synced list), Obsidian local graph (depth control).

**Encoding grammar, same in every view:** x-position = node type column (Regulation → Provision/Entry/Amendment → Standard → Grade → Requirement → TestMethod); hue = family; shape/icon + size = type (Standards largest); border weight + opacity = role (named 3 px ring, cited 2 px + footnote number matching the card chip, link 1 px, context 55 % opacity, label on hover); edges thin grey by default, labels only on the highlighted path, on hover, or at zoom ≥ 1; "replaced by" dashed; "postpones" dash-dot with its date window; no animated edges.

| View | Layout | Notes |
|---|---|---|
| (a) Answer graph, 0–40 nodes | ELK layered, direction RIGHT, partitioned type columns | fitView; looks deliberate at 3 nodes |
| (b) Overview, 344 nodes | One region per family (Cement · Steel · Gold · Laws & orders), layered inside; computed once and cached | semantic zoom (dots → short labels → full); `+N` hidden-children badges; minimap; search-to-focus; legend = filter |
| (c) Expanded standard, ~230 nodes | Grade groups → property groups (`data.group`) as compact list cards; a requirement becomes a node only when cited or clicked | incremental layout, existing nodes stay put; 250–350 ms enter animation (off with reduced motion) |
| (d) Session graph | Same columns; pin old nodes, place only new ones | All · Q1 · Q2 chips (showcase fading); question badges, not colour |

Interaction: hover → neighbours stay, rest fades; card chip hover ↔ node highlight (brushing and linking); click → read-only side panel (stored values, source file/page/clause, "why it's here"; never `original_text`, never scores); Fit / Back-to-answer buttons; `nodesDraggable=false`; keyboard: Tab between nodes, Enter opens panel, `/` focuses search; a **List** alternative of the same graph.

Performance: custom nodes memoised and node types defined outside components; narrow store selectors (hover state in a small store, not by rebuilding all nodes); zoom thresholds as boolean selectors; ELK in a Web Worker; `hidden` for collapse; no shadows on hundreds of nodes.

## 5. Engineering

Versions on npm 2026-12-11: React 19.3.1, Vite 8.4.2, Tailwind 4.3.5, shadcn CLI 4.24.1, **@xyflow/react 13.1.0 (v13 since 2026-11-16, breaking changes vs v12)**, elkjs 0.12.2, @dagrejs/dagre 3.1.4, zustand 5.1.0, @tanstack/react-query 5.108.7, react-router 8.5.4, eventsource-parser 4.1.3, @playwright/test 1.66.0, @axe-core/playwright 4.14.1.

- **SSE over POST:** `fetch` + `ReadableStream` + `eventsource-parser`. Not `@microsoft/fetch-event-source` (no release since 2021; it auto-retries and re-POSTs when the tab is hidden, which would re-send questions). Never auto-retry `/api/ask`; Stop via `AbortController`; start the request from the submit handler, not `useEffect` (StrictMode double-POST); keep-alive comments feed a stall watchdog.
- **Serving:** multi-stage Dockerfile (node build → `nginxinc/nginx-unprivileged`), nginx `location = /api/ask` with `proxy_buffering off`, `proxy_cache off`, `gzip off`, `proxy_http_version 1.1`, `Connection ""`, `proxy_read_timeout 300s`; `/api/` proxied normally; SPA fallback; `index.html` no-cache, `/assets/` immutable; `resolver 127.0.0.11` + variable upstream so nginx starts even before the backend; port `127.0.0.1:5173:8080`. Caddy is a simpler alternative (flushes SSE automatically).
- **Vite dev proxy** (`http-proxy-3`) does not buffer SSE; target `http://127.0.0.1:8000` from the host.
- **State:** TanStack Query for GET endpoints (`/api/graph` `staleTime: Infinity`, health polled until ready); a `useReducer` state machine for the ask stream (idle → queued → streaming → answered | refused | couldnt_confirm | error | rate_limited | not_ready); small Zustand store for graph hover/selection.
- **Tabs:** shadcn Tabs with the tab in the URL hash (`#/analyze`, `#/graph`) → deep links and screenshot URLs, no router needed.
- **Fonts:** self-hosted via @fontsource; no CDN.
- **Playwright:** `fullyParallel`, 3 workers on the 8 GB Mac; projects 1440×900, 1280×800, 390×844; `toHaveScreenshot` with animations disabled and dynamic parts masked; final states mocked with `route.fulfill` (it cannot stream), intermediate states (queued, partial steps) with an `addInitScript` fetch stub the test pushes events into; `/api/graph` from a fixture; a small opt-in `live` project (1 worker, 90 s timeout) against the real stack that checks structure, not pixels; axe-core with WCAG 2.2 AA tags on every state; a separate screenshot sweep script (one browser, many contexts, `Promise.all` with a concurrency cap of 3). Baselines are platform-specific: generate and compare on the same machine.

## Sources

UX: lawsofux.com · nngroup.com/articles/{ten-usability-heuristics, response-times-3-important-limits, progress-indicators, skeleton-screens, progressive-disclosure, layer-cake-pattern-scanning, empty-state-interface-design, error-message-guidelines, explainable-ai, complex-application-design} · arxiv.org/pdf/2501.01303 · gov.uk/guidance/government-design-principles · design-system.service.gov.uk/components · shapeof.ai/patterns/{stream-of-thought, citations} · langchain.com/breakoutagents/perplexity · elicit.com/blog/living-documents-ai-ux · consensus.app/home/blog/introducing-the-consensus-meter · help.kagi.com/kagi/ai/quick-answer.html · linear.app/now/behind-the-latest-design-refresh · calmtech.com · w3.org/WAI/WCAG22/quickref · developer.mozilla.org (ARIA live regions).

Visual: claude.com/blog/improving-frontend-design-through-skills · pixelslop ai-slop-patterns · radix-ui.com/colors (understanding the scale) · evilmartians.com (OKLCH) · w3.org/WAI/WCAG22/Understanding/non-text-contrast · carbondesignsystem.com type sets · primer.style typography · vercel.com/geist/typography · practicaltypography.com/line-length.html · fontsource.org (IBM Plex Sans Devanagari, Atkinson Hyperlegible Next) · blog.adobe.com (Source Serif optical sizes) · vitsoe.com/good-design.

Graph: Shneiderman 1996 · van Ham & Perer 2009 (dig.cmu.edu) · Munzner marks & channels (cs.ubc.ca/~tmm) · cambridge-intelligence.com {10-rules-great-graph-design, visualize-large-networks, how-to-fix-hairballs} · linkurious.com Ogma notes · yworks.com collapsing groups · docs.kumu.io {showcase, focus, views} · neo4j.com Bloom perspectives and legend · obsidian.md/help/plugins/graph · reactflow.dev {layouting, sub-flows, performance, accessibility, expand-collapse} · eclipse.dev/elk reference · github.com/kieler/elkjs · dig.cmu.edu/data-navigator.

Engineering: github.com/rexxars/eventsource-parser · github.com/Azure/fetch-event-source · nginx.org proxy module · caddyserver.com reverse_proxy · vite.dev server options · docs.docker.com compose depends_on · ui.shadcn.com {installation/vite, tailwind-v4} · reactflow.dev/learn/troubleshooting/migrate-to-v13 · playwright.dev {docker, test-snapshots, mock, accessibility-testing, release-notes} · react.dev StrictMode.
