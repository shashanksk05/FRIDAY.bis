"""FRIDAY's question-answering pipeline as a LangGraph state machine.

  input_guard ─► condense ─► scope_guard ─► retrieve ─► add_named ─► expand_graph ─► generate ─► check_answer ─► finish
      │                          │              │  ▲                                     ▲   │          │
   blocked                   off topic      weak │  └── rephrase (once)                  └───┘ retry    │ still failing
      ▼                          ▼              ▼                                      once           ▼
     END                        END         no_context ─► END                               extractive ─► finish

Each node is a small function over the shared RAGState. The nodes call the existing core RAG pieces
(store.vector_search / expand, the embedder, the LLM), so storage and models stay swappable.
When LANGSMITH_TRACING=true every run, node and Gemini call shows up in LangSmith.
"""
from __future__ import annotations

import logging
import operator
import re
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from backend import guardrails as gr
from backend.data import extract_numbers
from backend.llm import LLMError

log = logging.getLogger("friday")

MAX_ANSWER_ATTEMPTS = 2  # first answer + one corrected retry


class RAGState(TypedDict, total=False):
    query: str                 # the user's question (already normalised + personal data redacted)
    history: list[dict]
    k: int
    domain: str | None
    search_q: str              # standalone search query (follow-ups rewritten)
    top_score: float           # best raw vector similarity, before the keyword bonus
    named: list[str]           # standards the user named ("IS 269")
    retried: bool              # rephrase-and-search-again already used
    hits: list[dict]           # numbered excerpts given to the LLM
    std_ids: list[str]
    graph: list[dict]          # expanded graph records for std_ids
    text: str
    note: str
    blocked_by: str | None
    generated: bool            # text came from the LLM (so it must pass check_answer)
    attempts: int
    problems: list[str]
    graph_ids: list[str]       # standards the final answer actually uses -> knowledge graph
    path: Annotated[list[str], operator.add]


def _context(hits: list[dict]) -> str:
    return "\n\n".join(f"[{i}] {h['text']}" for i, h in enumerate(hits, 1))


_PART_RE = re.compile(r"\bpart\s*\(?\s*(\d+)", re.I)
_NUM_RE = re.compile(r"\bIS\s*(\d+)")


def narrow_named(named: list[str], query: str, ranked: list[dict], limit: int, per_number: int = 2) -> list[str]:
    """'IS 4031' matches all 15 parts of the standard. Keep the part the user asked for ("Part 3"), otherwise
    the parts that retrieval ranks highest (at most `per_number` per IS number and `limit` overall), so a
    multi-part standard can't flood the context and the graph."""
    asked = set(_PART_RE.findall(query))
    if asked:
        named = [i for i in named if not _PART_RE.search(i) or _PART_RE.search(i).group(1) in asked] or named
    rank = {sid: n for n, sid in enumerate(dict.fromkeys(h["standard_id"] for h in ranked))}
    named = sorted(named, key=lambda i: rank.get(i, len(rank)))   # stable: unranked keep dataset order

    def number(sid):
        m = _NUM_RE.search(sid)
        return m.group(1) if m else sid

    # every IS number the user named gets its best part first; second parts only fill spare room
    picked: list[str] = []
    for round_ in range(per_number):
        seen: dict[str, int] = {}
        for sid in named:
            n = number(sid)
            seen[n] = seen.get(n, 0) + 1
            if seen[n] == round_ + 1 and sid not in picked:
                picked.append(sid)
    picked = picked[:limit]
    mentioned = extract_numbers(query)                             # keep the order the user named them in
    return sorted(picked, key=lambda i: mentioned.index(number(i)) if number(i) in mentioned else len(mentioned))


def build_pipeline(fr):
    """Compile the graph for one Friday instance. Nodes read fr.llm at call time, so the LLM can be
    swapped (e.g. after re-checking the API key) without rebuilding."""
    from backend.rag import CONDENSE_PROMPT, REPHRASE_PROMPT, SYSTEM, _words

    def node(name):
        def wrap(fn):
            def run(s: RAGState):
                out = fn(s) or {}
                out["path"] = [name]
                return out
            run.__name__ = name
            return run
        return wrap

    # ---------------------------------------------------------------- guards
    @node("input_guard")
    def input_guard(s):
        q = s["query"]
        if len(q) > gr.MAX_QUERY_CHARS:
            return {"blocked_by": "too_long", "text": gr.REFUSALS["too_long"]}
        user_turns = [m["content"] for m in s.get("history", []) if m["role"] == "user"]
        if gr.is_injection(q) or any(gr.is_injection(t) for t in user_turns):
            return {"blocked_by": "injection", "text": gr.REFUSALS["injection"]}
        return {}

    @node("condense")
    def condense(s):
        """Turn a follow-up ('what about 43 grade?') into a standalone search query."""
        q, history = s["query"], s.get("history", [])
        if not history or not fr.llm:
            return {"search_q": q}
        convo = "\n".join(f"{m['role']}: {m['content'][:300]}" for m in history[-4:])
        try:
            out = fr.llm.complete(CONDENSE_PROMPT, [{"role": "user", "content": f"{convo}\nuser: {q}"}],
                                  max_tokens=80)
            return {"search_q": out or q}
        except LLMError as e:
            log.warning("follow-up rewrite failed, searching with the raw question: %s", e)
            return {"search_q": q}

    @node("scope_guard")
    def scope_guard(s):
        """BIS keywords pass straight through; vaguer questions are classified by the LLM."""
        if gr.has_bis_terms(s["search_q"]) or gr.has_bis_terms(s["query"]) or not fr.llm:
            return {}
        if gr.classify_scope(fr.llm, s["search_q"]):
            return {}
        return {"blocked_by": "off_topic", "text": gr.REFUSALS["off_topic"]}

    # ---------------------------------------------------------------- retrieval
    @node("retrieve")
    def retrieve(s):
        sq, k, domain = s["search_q"], s.get("k", 4), s.get("domain")
        pool = fr.store.vector_search(fr.embedder.embed_query(sq), k * 5, domain)
        top = max((float(h.get("score", 0)) for h in pool), default=0.0)
        # hybrid ranking: vector similarity + a small keyword-overlap bonus (helps exact terms such as
        # 'penalty', 'licence', 'QCO' that embeddings can blur)
        qw = _words(sq)
        if not qw & {"source", "verify", "verified", "updated", "url", "link", "website"}:
            pool = [h for h in pool if h["section"] != "Source and verification"] or pool
        docs = [_words(h["text"]) for h in pool]
        df = {w: sum(w in d for d in docs) for w in qw}      # rare words in the pool count more
        wsum = sum(1 / (1 + df[w]) for w in qw) or 1.0
        for h, d in zip(pool, docs):
            overlap = sum(1 / (1 + df[w]) for w in qw if w in d) / wsum
            h["score"] = float(h.get("score", 0)) + 0.8 * overlap
        pool.sort(key=lambda h: -h["score"])
        named = narrow_named(fr.store.find_standards(extract_numbers(sq), domain), sq, pool, fr.max_standards)
        return {"hits": fr._diversify(pool, k), "top_score": top, "named": named}

    def relevance(s) -> str:
        """Step 5: weak retrieval -> rephrase and search once more; still weak -> say so, don't guess."""
        floor = getattr(fr.embedder, "min_relevance", 0.0)
        if s["named"] or s["top_score"] >= floor:
            return "add_named"
        if fr.llm and not s.get("retried"):
            return "rephrase"
        return "no_context"

    @node("rephrase")
    def rephrase(s):
        try:
            out = fr.llm.complete(REPHRASE_PROMPT, [{"role": "user", "content": s["search_q"]}], max_tokens=80)
        except LLMError as e:
            log.warning("rephrase failed: %s", e)
            out = ""
        return {"search_q": out or s["search_q"], "retried": True}

    @node("no_context")
    def no_context(s):
        return {"blocked_by": "no_context", "text": gr.REFUSALS["no_context"], "hits": []}

    @node("add_named")
    def add_named(s):
        """If the user names a standard ("IS 269"), make sure its clauses are included."""
        hits = list(s["hits"])
        seen = {h["id"] for h in hits}
        for sid in s["named"]:
            for c in fr.store.chunks_for_standard(sid, 3):
                if c["id"] not in seen:
                    hits.append(c)
                    seen.add(c["id"])
        std_ids: list[str] = []
        for sid in s["named"] + [h["standard_id"] for h in hits]:
            if sid not in std_ids:
                std_ids.append(sid)
        return {"hits": hits, "std_ids": std_ids[: fr.max_standards]}

    @node("expand_graph")
    def expand_graph(s):
        hits, std_ids = list(s["hits"]), list(s["std_ids"])
        graph = fr.store.expand(std_ids)
        # Bring in the order (QCO) that governs the best-matching standard, so the answer can say
        # whether the product is legally compulsory - not just what its limits are.
        top = graph[0] if graph else None
        if top and top["std"].get("kind") == "standard":
            seen = {h["id"] for h in hits}
            for gid in [g["id"] for g in top.get("regs", []) if g["rel"] == "GOVERNED_BY"][:1]:
                if gid not in std_ids:
                    std_ids.append(gid)
                    for c in fr.store.chunks_for_standard(gid, 2):
                        if c["id"] not in seen:
                            hits.append(c)
                            seen.add(c["id"])
                    graph = fr.store.expand(std_ids)
        return {"hits": hits, "std_ids": std_ids, "graph": graph}

    # ---------------------------------------------------------------- answer
    @node("generate")
    def generate(s):
        hits = s["hits"]
        if not fr.llm:
            return {"text": fr._extractive(hits), "generated": False}
        msgs = [{"role": m["role"], "content": m["content"]} for m in s.get("history", [])[-6:]]
        user = f"Context:\n{_context(hits)}\n\nQuestion: {s['query']}"
        if s.get("problems"):
            user += ("\n\nYour previous answer had problems: " + "; ".join(s["problems"]) +
                     ". Answer again using only facts, numbers and IS codes from the context, with [n] citations.")
        msgs.append({"role": "user", "content": user})
        try:
            text = fr.llm.complete(SYSTEM, msgs)
        except LLMError as e:
            return {"text": fr._extractive(hits), "generated": False,
                    "note": f"{e} Showing the closest clauses instead."}
        return {"text": text, "generated": True, "attempts": s.get("attempts", 0) + 1}

    @node("check_answer")
    def check_answer(s):
        """Step 5 + output guardrail: every IS code, number and citation must come from the excerpts."""
        problems = gr.check_answer(s["text"], _context(s["hits"]), s["query"] + " " + s["search_q"],
                                   len(s["hits"]))
        if problems:
            log.info("answer check failed (attempt %s): %s", s.get("attempts"), "; ".join(problems))
        return {"problems": problems}

    def after_check(s) -> str:
        if not s["problems"]:
            return "finish"
        return "generate" if s.get("attempts", 0) < MAX_ANSWER_ATTEMPTS else "extractive"

    @node("extractive")
    def extractive(s):
        return {"text": fr._extractive(s["hits"]), "generated": False,
                "note": "FRIDAY couldn't verify a generated answer against the records, "
                        "so it is showing the closest clauses instead."}

    @node("finish")
    def finish(s):
        """The knowledge graph shows what the answer actually uses: the standards it cites, plus any
        standard the user named."""
        hits = s["hits"]
        cited = [hits[i]["standard_id"] for i in gr.cited_indexes(s["text"], len(hits))]
        ids: list[str] = []
        for sid in s["named"] + cited:
            if sid not in ids:
                ids.append(sid)
        return {"graph_ids": ids[: fr.max_standards + 1]}

    g = StateGraph(RAGState)
    for fn in (input_guard, condense, scope_guard, retrieve, rephrase, no_context, add_named, expand_graph,
               generate, check_answer, extractive, finish):
        g.add_node(fn.__name__, fn)
    g.add_edge(START, "input_guard")
    g.add_conditional_edges("input_guard", lambda s: "stop" if s.get("blocked_by") else "go",
                            {"stop": END, "go": "condense"})
    g.add_edge("condense", "scope_guard")
    g.add_conditional_edges("scope_guard", lambda s: "stop" if s.get("blocked_by") else "go",
                            {"stop": END, "go": "retrieve"})
    g.add_conditional_edges("retrieve", relevance, ["add_named", "rephrase", "no_context"])
    g.add_edge("rephrase", "retrieve")
    g.add_edge("no_context", END)
    g.add_edge("add_named", "expand_graph")
    g.add_edge("expand_graph", "generate")
    g.add_conditional_edges("generate", lambda s: "check_answer" if s["generated"] else "finish",
                            ["check_answer", "finish"])
    g.add_conditional_edges("check_answer", after_check, ["finish", "generate", "extractive"])
    g.add_edge("extractive", "finish")
    g.add_edge("finish", END)
    return g.compile()


def run(fr, query: str, history: list[dict], k: int, domain: str | None) -> dict:
    t0 = time.perf_counter()
    state = fr.pipeline.invoke(
        {"query": query, "history": history, "k": k, "domain": domain, "path": []},
        config={"run_name": "FRIDAY question", "metadata": {"k": k, "domain": domain or "all"}},
    )
    log.info("path=%s blocked=%s %.2fs", ">".join(state["path"]), state.get("blocked_by"),
             time.perf_counter() - t0)
    return state
