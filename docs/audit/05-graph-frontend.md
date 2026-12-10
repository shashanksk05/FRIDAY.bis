# Audit 5: v2 knowledge-graph traceback and frontend

_Subagent audit, 2026-12-10. 5 questions run offline (extractive answers) plus a read of all the frontend code; the UI wasn't launched. Output: `experiments/data/kg_out.txt`; script `experiments/scripts/kg_audit.py`._

## 1. Traceback chain (answer → [n] → excerpt → node → relation)
- **High** `markdown.tsx:13`, `ChatPage.tsx:48,60`: `onCite` gets no index. Clicking [2] toggles the whole source list; nothing scrolls to or highlights source 2. No aria-label.
- **High:** the chain stops at the excerpt. A source card doesn't link to its node, and a node doesn't list its [n] excerpts.
- **High** `viz.py:128-135`: links between hubs come only from *shared* tests, refs or regs. Direct relations are never drawn. In Q3, IS 16993 is GOVERNED_BY the Cement QCO and both are hubs, but there is no edge between them.
- **Med** `GraphPage.tsx:39`: "Shares 0 test methods with X"; the legend text is wrong.
- **Med** `api.py:146`: highlight = the first 2 hubs, not the named or cited ones.
- **Med:** fake 1.0 scores, hybrid scores up to 1.67, bars clamped at 100%.
- **Med** `App.tsx:68`: the graph always shows the *latest* answer, even when opened from an older one.

## 2. Graph payload
- **High:** overloaded hubs. IS 1786 has 94 items, IS 269 has 53; an opened group stacks about 40 leaves, roughly 2,800px tall. Filter to the grades or metrics asked about.
- **High:** wrong standards surfaced.
  - Q3 "ISI mandatory for OPC" shows IS 16993 Microfine and leaves out IS 269.
  - Q5 adds IS 4031 Part 14 (false set) via `narrow_named` `per_number=2`.
- **Med:** in Q1 the QCO is in the context but not cited, so `finish` drops it from the graph.
- **Med:** regulation hubs never get a badge; badge details sit only in a tooltip. Badges checked were correct for their own standard.

## 3. Charts
- **Med:** Q2 (Fe 500 vs Fe 500D) charts all 9 grades in 8 charts; the cap silently drops sulphur. Q3 (a legal question) shows an irrelevant strength chart. Series labels are inconsistent.
- **Low:** legend hidden, no y-axis unit, no text alternative.

## 4. What the user sees
- **High (main cause of "not readable"):** the extractive fallback (`rag.py:145-151`) dumps 3 clauses cut at 260 characters ("soundnes [1]"). Q1 never states 53 MPa.
- **Med:** the Graph page doesn't explain itself: the legend omits QCO and product nodes, there's no reason per hub, no `:focus-visible`, no list view.

## 5. Proposed "How FRIDAY got this answer" design (input to D-16/D-17)
API `trace`:
```
trace: {
  steps: [{node, label, detail}],
  search_query, rephrased, top_score, relevance_floor,
  mode: "generated"|"extractive"|"llm_failed", check_problems: [],
  standards: [{id, reason: "named"|"cited"|"governing_order"|"retrieved", cited_by: [n], role}],
  sources: [{..., vector_score, keyword_bonus, injected_because, used_in_answer}]
}
```
- Graph links with a type: `{a, b, rel: "GOVERNED_BY"|"TESTED_BY"|"REFERS_TO"}`.
- Chat: a stepper; standard chips that carry their reason; [n] scrolls to its source; a banner when the answer is extractive.
- Graph: belongs to the selected answer; reasons and [n] on each hub; solid labelled edges for direct relations; groups filtered to the asked grades; an accessible list view.
