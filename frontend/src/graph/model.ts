// The graph's visual grammar (docs/10-frontend-plan.md §6), with no React in it so it can be unit-tested.
// x = type column · hue = family · shape = type · border/opacity = role.
import type { Graph, GraphNode, NodeLabel } from "@/api/types";

export type Family = "cement" | "steel" | "gold" | "law" | "other";

export const FAMILY_NAME: Record<Family, string> = {
  cement: "Cement",
  steel: "Steel",
  gold: "Gold",
  law: "Laws & orders",
  other: "Other",
};

export const TYPE_NAME: Record<NodeLabel, string> = {
  Standard: "Standard",
  Grade: "Grade",
  Requirement: "Requirement",
  TestMethod: "Test method",
  Amendment: "Amendment",
  Regulation: "Act, rule or order",
  RegulationItem: "Order entry",
  Provision: "Rule",
};

/** Left-to-right column per type: Regulation → Provision/Entry/Amendment → Standard → Grade → Requirement → Test. */
export const COLUMN: Record<NodeLabel, number> = {
  Regulation: 0,
  Provision: 1,
  RegulationItem: 1,
  Amendment: 1,
  Standard: 2,
  Grade: 3,
  Requirement: 4,
  TestMethod: 5,
};

/** Fixed node sizes (px). The layout engine needs them before the nodes render. */
export const SIZE: Record<NodeLabel | "group", { w: number; h: number }> = {
  Standard: { w: 232, h: 68 },
  Grade: { w: 156, h: 40 },
  Requirement: { w: 252, h: 56 },
  TestMethod: { w: 200, h: 48 },
  Amendment: { w: 176, h: 44 },
  Regulation: { w: 220, h: 60 },
  RegulationItem: { w: 200, h: 44 },
  Provision: { w: 220, h: 52 },
  group: { w: 260, h: 0 }, // height from its rows: groupHeight()
};

export const GROUP_ROW = 22;
export const GROUP_HEAD = 34;
export const GROUP_MAX_ROWS = 9;
export const groupHeight = (rows: number) => GROUP_HEAD + Math.min(rows, GROUP_MAX_ROWS) * GROUP_ROW + (rows > GROUP_MAX_ROWS ? 10 : 8);

const LAW: NodeLabel[] = ["Regulation", "RegulationItem", "Provision"];

/** "std:IS-1489-1-2015" → "IS 1489 (Part 1):2015"; "std:IS-1786-2008" → "IS 1786:2008". */
export function isNumberFromId(id: string): string | null {
  const m = /^(?:std|grade|req|amd|tm):IS-([^:]+)/.exec(id);
  if (!m) return null;
  const parts = m[1].split("-");
  const year = parts.length > 1 && /^\d{4}$/.test(parts[parts.length - 1]) ? parts.pop() : undefined;
  const [num, part] = parts;
  return `IS ${num}${part ? ` (Part ${part})` : ""}${year ? `:${year}` : ""}`;
}

/** The standard id a grade/requirement/amendment id belongs to, e.g. "grade:IS-1786-2008:Fe500D" → "std:IS-1786-2008". */
export function standardIdOf(id: string): string | null {
  const m = /^(?:grade|req|amd):([^:]+)/.exec(id);
  return m ? `std:${m[1]}` : null;
}

/** IS number shown on a node: from full data when present, else parsed from the id. */
export function isNumberOf(n: GraphNode): string | null {
  const d = n.data as { is_number?: string; year?: string };
  if (d.is_number) return d.year ? `${d.is_number}:${d.year}` : d.is_number;
  return isNumberFromId(n.id);
}

/**
 * Family of every node. Only Standards carry `data.category`; laws are their own family; everything else
 * inherits from its standard (by id, then by edges), using `known` (from the overview) for nodes whose
 * standard is not in this graph.
 */
export function familyMap(g: Graph, known?: Map<string, Family>): Map<string, Family> {
  const fam = new Map<string, Family>();
  const cat = (n: GraphNode): Family | null => {
    const c = (n.data as { category?: string }).category;
    return c === "cement" || c === "steel" || c === "gold" ? c : null;
  };
  for (const n of g.nodes) {
    if (LAW.includes(n.label)) fam.set(n.id, "law");
    else if (n.label === "Standard") {
      const c = cat(n) ?? known?.get(n.id) ?? null;
      if (c) fam.set(n.id, c);
    }
  }
  // by id: grade/req/amd → their standard
  for (const n of g.nodes) {
    if (fam.has(n.id)) continue;
    const sid = standardIdOf(n.id) ?? (n.data as { standard_id?: string }).standard_id ?? null;
    const f = sid ? (fam.get(sid) ?? known?.get(sid)) : undefined;
    if (f) fam.set(n.id, f);
    else if (known?.has(n.id)) fam.set(n.id, known.get(n.id)!);
  }
  // by edges, a few rounds (test methods, standards without a category)
  for (let round = 0; round < 3; round++) {
    let changed = false;
    for (const e of g.edges) {
      const a = fam.get(e.from);
      const b = fam.get(e.to);
      if (a && a !== "law" && !b && !isLawId(e.to)) {
        fam.set(e.to, a);
        changed = true;
      } else if (b && b !== "law" && !a && !isLawId(e.from)) {
        fam.set(e.from, b);
        changed = true;
      }
    }
    if (!changed) break;
  }
  for (const n of g.nodes) if (!fam.has(n.id)) fam.set(n.id, "other");
  return fam;
}

const isLawId = (id: string) => /^(law|reg|item|prov):/.test(id);

/**
 * Split a requirement title into a name and a limit for two-line display. Handles both formats the API uses:
 * "Yield strength (0.2% proof stress): at least 500 MPa" and "Fe 550D: Elongation at break at least 14.5 %".
 */
export function splitRequirement(title: string): { name: string; limit: string } {
  const LIMIT = /\b(at least|at most|between|exactly|not more than|not less than|up to|maximum|minimum)\b/i;
  let prefix = "";
  let t = title.trim();
  const p = /^([^:]{1,24}):\s+(.+)$/.exec(t);
  if (p && LIMIT.test(p[2])) [prefix, t] = [p[1], p[2]];
  const withPrefix = (n: string) => (prefix ? `${prefix} · ${n}` : n);
  const lim = /^(.*?)(?::\s+|\s+)((?:at least|at most|between|exactly|not more than|not less than|up to|maximum|minimum)\b.*)$/i.exec(t);
  if (lim && lim[1]) return { name: withPrefix(lim[1].replace(/:$/, "")), limit: lim[2] };
  const i = t.lastIndexOf(": ");
  if (i > 0) return { name: withPrefix(t.slice(0, i)), limit: t.slice(i + 2) };
  return prefix ? { name: prefix, limit: t } : { name: t, limit: "" };
}

/** Grade id → the requirement grouping key; "-general" means the whole standard. */
export function gradeKeyOfRequirement(id: string): string | null {
  const m = /^req:[^:]+:([^:]+):/.exec(id);
  return m ? m[1] : null;
}

/** Fields that never reach the screen: BIS clause text stays private (D-65); ids and internals are noise. */
export const HIDDEN_FIELDS = new Set([
  "original_text", // D-65
  "id", "title", "plain_name", "standard_id", "test_method_id", "metric", "category", "kind", "grade_id",
  "regulation_id", "standard_ref", "amended_by", "review", "review_note", "confidence", "serial",
  // shown as the description paragraph instead
  "summary", "plain_rule", "plain_description", "plain_summary",
]);

/** The plain-language description of a node, if its data has one. */
export function descriptionOf(data: Record<string, unknown>): string | null {
  for (const k of ["plain_rule", "plain_description", "plain_summary", "summary"]) {
    const v = data[k];
    if (typeof v === "string" && v.trim()) return v;
  }
  return null;
}

export const FIELD_LABEL: Record<string, string> = {
  is_number: "Standard number",
  year: "Year",
  status: "Status",
  metric_label: "Property",
  value: "Value",
  unit: "Unit",
  limit_type: "Limit",
  condition: "Applies when",
  group: "Group",
  grade: "Grade",
  code: "Grade",
  name: "Name",
  number: "Number",
  date: "Date",
  issued: "Issued",
  published: "Published",
  in_force_from: "In force from",
  in_force_text: "In force",
  valid_from: "Valid from",
  valid_until: "Valid until",
  effective_from: "In force from",
  product: "Product",
  topic: "Topic",
  note: "Note",
};

export function humanise(key: string): string {
  return FIELD_LABEL[key] ?? key.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}

export function formatValue(key: string, v: unknown): string {
  if (v === null || v === undefined || v === "") return "—";
  if (key === "limit_type") return ({ min: "at least", max: "at most", range: "between", exact: "exactly" } as Record<string, string>)[String(v)] ?? String(v);
  if (typeof v === "number") return Number.isInteger(v) ? v.toLocaleString("en-IN") : String(v);
  if (typeof v === "string" && /^-?\d+(\.\d+)?$/.test(v)) return formatValue(key, Number(v));
  if (Array.isArray(v)) return v.map(String).join(", ");
  if (typeof v === "object") return JSON.stringify(v);
  return String(v).replace(/_/g, " ");
}
