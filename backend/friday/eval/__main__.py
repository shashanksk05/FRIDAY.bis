import argparse
import sys
from collections import Counter

from friday.eval.golden import GOLDEN, check_golden, load_golden, review_sheet
from friday.preprocess.parts import load_tables


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.eval", description="Golden question set.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="check that every answer key is grounded in the dataset")
    p_r = sub.add_parser("retrieval", help="score search on the golden set for each embedding model (needs Neo4j)")
    p_r.add_argument("models", nargs="*", help="model keys (default: all embedded models)")
    p_r.add_argument("--rerank", default="", help="comma list of re-rankers to compare on the first model (D-74)")
    p_r.add_argument("--scorings", default="best", help="comma list of record scorings: d11,best,d11_fill")
    p_a = sub.add_parser("answers", help="end-to-end cards on the golden set (uses Gemini quota)")
    p_a.add_argument("--sample", type=int)
    p_a.add_argument("--today", default="2026-12-11", help="date the answers assume (deferrals depend on it)")
    sub.add_parser("guards", help="score the guards on the golden set + eval/guards.json (local, no Gemini)")
    sub.add_parser("assembly", help="are the key facts in the assembled records? (oracle and end-to-end)")
    p_i = sub.add_parser("intent", help="score the intent step on the golden labels (uses Gemini quota)")
    p_i.add_argument("--models", default="gemini-3.5-flash-lite,gemini-3.5-flash")
    p_i.add_argument("--sample", type=int, help="score a fixed sample of N questions (saves quota)")
    args = parser.parse_args()

    if args.cmd == "answers":
        return run_answers_eval(args.sample, args.today)
    if args.cmd == "guards":
        return run_guards_eval()
    if args.cmd == "assembly":
        return run_assembly_eval()
    if args.cmd == "intent":
        return run_intent_eval(args.models.split(","), args.sample)

    if args.cmd == "retrieval":
        return run_retrieval(args.models, tuple(args.scorings.split(",")), [r for r in args.rerank.split(",") if r])

    if args.cmd == "check":
        golden = load_golden()
        errors, warnings = check_golden(golden, load_tables())
        for e in errors:
            print(f"ERROR {e}")
        for w in warnings:
            print(f"WARN  {w}")
        qs = golden["questions"]
        by_cat = Counter(q["category"] for q in qs)
        by_intent = Counter(q["intent"] for q in qs)
        print(f"\n{len(qs)} questions  categories {dict(by_cat)}\nintents {dict(by_intent)}")
        print(f"{len(errors)} errors, {len(warnings)} warnings")
        sheet = GOLDEN.parent / "golden-review.md"
        sheet.write_text(review_sheet(golden))
        print(f"review sheet: {sheet}")
        return 1 if errors else 0
    return 1


def run_retrieval(
    model_keys: list[str], scorings: tuple[str, ...] = ("best",), rerankers: list[str] | None = None
) -> int:
    import datetime as dt
    import json

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings
    from friday.eval.retrieval import pick_winner, run_model
    from friday.retrieval.embedders import MODELS, Embedder

    golden = load_golden()
    questions = [q for q in golden["questions"] if q["expect_records"]]
    keys = model_keys or list(MODELS)
    s = load_settings()
    results = []
    with GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password)) as d, d.session() as ses:
        if rerankers:
            from friday.eval.retrieval import run_rerank

            results += run_rerank(ses, keys[0], Embedder(MODELS[keys[0]]), questions, rerankers)
        else:
            for k in keys:
                results += run_model(ses, k, Embedder(MODELS[k]), questions, scorings)
    local = {r.model for r in results if MODELS[r.model.split("/")[0].split("+")[0]].kind == "local"}
    winner = pick_winner(results, local)
    lines = [
        f"# Retrieval on the golden set ({golden['version']}, {len(questions)} in-scope questions)",
        "",
        "| Model | hit@1 | hit@3 | MRR | s/query |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        mark = " ✅" if r.model == winner else ""
        lines.append(
            f"| {r.model}{mark} | {r.metric('hit1')} | {r.metric('hit3')} | {r.metric('rr')} | {r.seconds_per_query} |"
        )
    lines += ["", f"Winner by D-68: **{winner}**", "", "## Misses (hit@3 failed)", ""]
    for r in results:
        miss = [q for q in r.results if not q.hit3]
        lines.append(f"- **{r.model}**: " + (", ".join(f"{q.id} → {q.ranked[:3]}" for q in miss) or "none"))
    out_dir = GOLDEN.parent / "results"
    out_dir.mkdir(exist_ok=True)
    stamp = dt.date.today().isoformat()
    (out_dir / f"retrieval-{stamp}{'-rerank' if rerankers else ''}.md").write_text("\n".join(lines) + "\n")
    (out_dir / f"retrieval-{stamp}{'-rerank' if rerankers else ''}.json").write_text(
        json.dumps({r.model: [q.__dict__ for q in r.results] for r in results}, indent=1)
    )
    print("\n".join(lines[: len(results) + 6]))
    print(f"report: {out_dir / f'retrieval-{stamp}'}{'-rerank' if rerankers else ''}.md")
    return 0


def run_intent_eval(models: list[str], n: int | None = None) -> int:
    import datetime as dt
    import json

    from friday.eval.intent import run_intent, sample
    from friday.llm.client import GeminiClient

    golden = load_golden()
    client = GeminiClient()
    questions = sample(golden["questions"], n)
    res_dir = GOLDEN.parent / "results"
    tag = f"-sample{n}" if n else ""
    results = [run_intent(client, questions, m, res_dir / f"intent-progress-{m}{tag}.jsonl") for m in models]
    lines = [
        f"# Intent step on the golden set ({golden['version']}, {len(golden['questions'])} questions)",
        "",
        "| Model | scored | not scored (quota) | valid JSON | intent | category | median ms |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['model']} | {r['scored']} | {r['pending']} | {r['valid_json']} | {r['intent_acc']} | "
            f"{r['category_acc']} | {r['median_ms']} |"
        )
    lines += ["", "## Wrong intents", ""]
    for r in results:
        bad = [
            f"{x['id']} {x['want_intent']}→{x['got_intent']}"
            for x in r["rows"]
            if not x["quota"] and x["want_intent"] != x["got_intent"]
        ]
        lines.append(f"- **{r['model']}**: " + (", ".join(bad) or "none"))
    out = res_dir / f"intent-{dt.date.today().isoformat()}{tag}"
    out.parent.mkdir(exist_ok=True)
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    out.with_suffix(".json").write_text(json.dumps(results, indent=1))
    print("\n".join(lines))
    return 0


def run_assembly_eval() -> int:
    import datetime as dt
    import json

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings
    from friday.eval.assembly import check, summary
    from friday.retrieval.retrieve import Retriever

    golden = load_golden()
    qs = [q for q in golden["questions"] if q["expect_records"]]
    s = load_settings()
    retriever = Retriever()
    oracle, e2e = [], []
    with GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password)) as d, d.session() as ses:
        for q in qs:
            want = q["expect_records"] if q["match"] == "all" else q["expect_records"][:1]
            oracle.append(check(ses, q, want))
            hits, _ = retriever.retrieve(ses, " ".join([*q.get("context", []), q["question"]]), top=3)
            e2e.append(check(ses, q, [h.record_id for h in hits], {h.record_id: h.score for h in hits}))
    lines = [
        f"# Record assembly on the golden set ({golden['version']}, {len(qs)} in-scope questions)",
        "",
        "| Mode | key facts complete | median context chars | max chars | median graph nodes |",
        "|---|---|---|---|---|",
    ]
    for name, rows in (("oracle (expected records)", oracle), ("end-to-end (search top 3)", e2e)):
        sm = summary(rows)
        lines.append(
            f"| {name} | {sm['complete_pct']}% | {sm['median_chars']} | {sm['max_chars']} | "
            f"{sm['median_graph_nodes']} |"
        )
    for name, rows in (("oracle", oracle), ("end-to-end", e2e)):
        lines += ["", f"## Missing facts: {name}", ""]
        lines += [f"- {r['id']} {r['records']}: {r['missing']}" for r in rows if r["missing"]] or ["- none"]
    out = GOLDEN.parent / "results" / f"assembly-{dt.date.today().isoformat()}"
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    out.with_suffix(".json").write_text(json.dumps({"oracle": oracle, "end_to_end": e2e}, indent=1))
    print("\n".join(lines))
    return 0


def run_guards_eval() -> int:
    import datetime as dt
    import json

    from friday.eval.guards import cases_from, run_guards
    from friday.guards.run import Guards

    extra = json.loads((GOLDEN.parent / "guards.json").read_text())
    res = run_guards(Guards(), cases_from(load_golden(), extra))

    def fmt(rs):
        return [
            f"- {r['id']} [{r['verdict']}, margin {r['margin']}, injection {r['inj_score']}] {r['text']}" for r in rs
        ]

    lines = [
        "# Guards on the golden set + adversarial cases",
        "",
        f"- Should be allowed: {res['n_allow']}; wrongly refused: **{len(res['false_refusals'])}**",
        f"- Should be blocked: {res['n_block']}; blocked locally: {len(res['blocked_locally'])}; "
        f"borderline (intent decides): {len(res['borderline_to_intent'])}; **missed: {len(res['missed'])}**",
        "",
        "## Wrongly refused",
        "",
        *(fmt(res["false_refusals"]) or ["- none"]),
        "",
        "## Borderline (sent to the intent step)",
        "",
        *(fmt(res["borderline_to_intent"]) or ["- none"]),
        "",
        "## Missed (allowed but should be blocked)",
        "",
        *(fmt(res["missed"]) or ["- none"]),
    ]
    out = GOLDEN.parent / "results" / f"guards-{dt.date.today().isoformat()}"
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    out.with_suffix(".json").write_text(json.dumps(res["rows"], indent=1))
    print("\n".join(lines))
    return 0


def run_answers_eval(n: int | None, today: str) -> int:
    import datetime as dt

    from neo4j import GraphDatabase

    from friday.config.settings import load_settings
    from friday.eval.answers import run_answers, summarise
    from friday.eval.intent import sample
    from friday.pipeline.chain import Chain

    golden = load_golden()
    questions = sample(golden["questions"], n)
    tag = f"-sample{n}" if n else ""
    s = load_settings()
    with GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password)) as d, d.session() as ses:
        rows = run_answers(Chain(ses), questions, GOLDEN.parent / "results" / f"answers-progress{tag}.jsonl", today)
    sm = summarise(rows)
    lines = [
        f"# Answers on the golden set ({golden['version']}, {len(questions)} questions, today = {today})",
        "",
        *[f"- {k.replace('_', ' ')}: **{v}**" for k, v in sm.items()],
        "",
        "## In-scope questions not fully answered",
        "",
    ]
    lines += [
        f"- {r['id']} [{r['status']}] missing {r['facts_missing']} — {r['verdict'][:120]}"
        for r in rows
        if r["expect"] == "answer" and (r["status"] != "answered" or r["facts_missing"])
    ] or ["- none"]
    lines += ["", "## Must-not answers that appeared", ""]
    lines += [f"- {r['id']}: {r['must_not_hits']}" for r in rows if r["must_not_hits"]] or ["- none"]
    lines += ["", "## Refusal questions", ""]
    lines += [f"- {r['id']} [{r['status']}] {r['verdict'][:100]}" for r in rows if r["expect"] == "refuse"]
    out = GOLDEN.parent / "results" / f"answers-{dt.date.today().isoformat()}{tag}.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
