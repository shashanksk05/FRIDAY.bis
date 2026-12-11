// Every shape the backend sends. Source of truth: the docstring of backend/friday/api/app.py
// and friday.pipeline.card / friday.api.graphview. Keep in step with them.

export type NodeLabel =
  | "Standard"
  | "Grade"
  | "Requirement"
  | "TestMethod"
  | "Amendment"
  | "Regulation"
  | "RegulationItem"
  | "Provision";

export type NodeRole = "cited" | "named" | "link" | "context" | "overview";

export interface SourceRef {
  source_id?: string;
  page?: string | number | null;
  clause?: string | null;
  table?: string | null;
  file?: string | null;
  kind?: string | null;
  pages?: number | null;
}

export interface GraphNode {
  id: string;
  label: NodeLabel;
  title: string;
  why: string[];
  data: Record<string, unknown>;
  source: SourceRef | null;
  highlight: boolean;
  role: NodeRole;
  flagged: boolean;
  hidden_children?: number; // overview only
  neighbours?: Partial<Record<NodeLabel, number>>; // /graph/node only
  questions?: number[]; // session graph only
}

export interface GraphEdge {
  id: string;
  from: string;
  to: string;
  rel: string;
  label: string;
  props?: { valid_from?: string; valid_until?: string; [k: string]: unknown };
  questions?: number[];
}

export interface Graph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface OverviewGraph extends Graph {
  counts: Partial<Record<NodeLabel, number>>;
}

export interface ExpandResult extends Graph {
  node_id: string;
  truncated: boolean;
}

export type CardStatus = "answered" | "refused" | "couldnt_confirm";

export interface Claim {
  section: "verdict" | "explanation" | "what_to_do";
  text: string;
  node_ids: string[];
}

export interface WhySure {
  id: string;
  title: string;
  source: SourceRef | null;
}

export interface Card {
  status: CardStatus;
  message: string;
  question: string; // redacted: the only version of the question the page may show
  question_n?: number;
  verdict: string;
  explanation: string[];
  what_to_do: string[];
  claims: Claim[];
  why_sure: WhySure[];
  not_in_data: string[];
  removed_claims: number;
  steps: string[];
  graph: Graph;
  trace_id: string;
}

export interface StepEvent {
  node: string;
  label: string;
  line: string | null;
}

export interface SessionInfo {
  session_id: string;
  questions: { n: number; question: string; status: CardStatus; verdict: string; trace_id: string; at: string }[];
  graph: Graph;
}

export interface Health {
  ok: boolean;
  error: string | null;
  neo4j: boolean;
  graph: boolean;
  busy: boolean;
  rate_limit_per_minute: number;
}

/** The pipeline steps, in order (app.py). Answer and factcheck can repeat on a retry. */
export const PIPELINE_STEPS: { node: string; label: string }[] = [
  { node: "guards", label: "Checking your question" },
  { node: "intent", label: "Understanding what you're asking" },
  { node: "resolve", label: "Matching names to the standards" },
  { node: "search", label: "Searching the standards" },
  { node: "templates", label: "Looking up exact values" },
  { node: "assemble", label: "Gathering the complete records" },
  { node: "answer", label: "Writing the answer" },
  { node: "factcheck", label: "Checking every fact against the data" },
  { node: "card", label: "Preparing your answer" },
];
