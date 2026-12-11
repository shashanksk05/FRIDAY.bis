// Suggested follow-up questions (D-95), built from the answer graph and the overview, never by the LLM.
// At most 3; none when nothing fits.
import type { Card, OverviewGraph } from "@/api/types";

const gradeCode = (title: string) => title.replace(/\s*\(IS [^)]*\)$/, "").trim();

export function followUps(card: Card, ov: OverviewGraph | undefined, max = 3): string[] {
  if (card.status !== "answered") return [];
  const out: string[] = [];
  const add = (q: string) => {
    if (out.length < max && !out.includes(q)) out.push(q);
  };
  const nodes = card.graph.nodes;
  const inAnswer = new Set(nodes.map((n) => n.id));

  // 1. a sibling grade of a grade the answer used
  const grade = nodes.find((n) => n.label === "Grade" && (n.role === "named" || n.role === "cited"));
  if (grade && ov) {
    const stdEdge = ov.edges.find((e) => e.label === "has grade" && e.to === grade.id);
    const siblings = stdEdge
      ? ov.edges
          .filter((e) => e.label === "has grade" && e.from === stdEdge.from && e.to !== grade.id && !inAnswer.has(e.to))
          .map((e) => ov.nodes.find((n) => n.id === e.to))
          .filter((n) => n && (n.data as { status?: string }).status !== "superseded")
      : [];
    const code = gradeCode(grade.title);
    // prefer the same number with another suffix (Fe 550 vs Fe 550D), then the same suffix (Fe 500D → Fe 415D)
    const parse = (c: string) => {
      const m = /(\d+(?:\.\d+)?)\s*([A-Z]*)\s*$/i.exec(c);
      return { num: m ? Number(m[1]) : NaN, suffix: m ? m[2].toUpperCase() : "" };
    };
    const me = parse(code);
    const names = siblings.map((s) => gradeCode(s!.title));
    const sameNum = names.find((n) => parse(n).num === me.num);
    const sameSuffix = names
      .filter((n) => parse(n).suffix === me.suffix)
      .sort((a, b) => Math.abs(parse(a).num - me.num) - Math.abs(parse(b).num - me.num))[0];
    const after = sameNum ?? sameSuffix ?? names[0];
    if (after) add(`How is ${after} different from ${code}?`);
  }

  // 2. how a cited requirement is tested
  const req = nodes.find((n) => n.label === "Requirement" && n.role === "cited" && (n.data as { test_method_id?: string }).test_method_id);
  if (req) {
    const metric = String((req.data as { metric_label?: string }).metric_label ?? req.title.split(":")[0]);
    add(`How is ${metric.replace(/\s*\(.*\)$/, "").toLowerCase()} tested?`);
  }

  // 3. which order makes a standard's mark compulsory
  const std = nodes.find((n) => n.label === "Standard");
  if (std && ov) {
    const compulsory = ov.edges.some((e) => e.label === "made compulsory by" && e.from === std.id);
    const name = std.title.replace(/\s*\(.*$/, "").replace(/\s*\/.*$/, "").trim();
    if (compulsory && !nodes.some((n) => n.label === "Regulation")) add(`Is the ISI mark compulsory for ${name}?`);
    const amended = ov.edges.some((e) => e.label === "amends" && e.to === std.id);
    if (amended && !nodes.some((n) => n.label === "Amendment")) add(`What changed in the amendments to ${name}?`);
  }
  return out;
}
