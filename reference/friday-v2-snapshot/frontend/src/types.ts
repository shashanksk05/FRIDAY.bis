// Shapes of the JSON the FastAPI backend returns (backend/api.py, backend/viz.py).

export type BadgeLevel = 'mandatory' | 'pending' | 'unconfirmed' | 'voluntary' | 'method' | 'uploaded';

export interface Badge {
  level: BadgeLevel;
  label: string;
  detail: string;
}

export interface CategoryItem {
  id?: string;
  label: string;
  value: string;
  metric?: string;
}

export type CategoryKind = 'legal' | 'requirement' | 'test' | 'ref';

export interface Category {
  key: string;
  label: string;
  relation: string;
  kind: CategoryKind;
  items: CategoryItem[];
}

export interface GraphStandard {
  id: string;
  number: string;
  title: string;
  year: number | null;
  summary: string;
  domain: string;
  kind: 'standard' | 'regulation';
  products: string[];
  product_label: string;
  product_rel: string;
  highlight: boolean;
  categories: Category[];
  badge: Badge | null;
}

export interface GraphLink {
  a: string;
  b: string;
  tests: string[];
  refs: string[];
}

export interface GraphModel {
  standards: GraphStandard[];
  links: GraphLink[];
}

export interface Charts {
  strength: { ages: number[]; series: { name: string; data: (number | null)[] }[] } | null;
  compare: { metric: string; unit: string; kind: string; series: { name: string; value: number }[] }[];
}

export interface Source {
  n: number;
  id: string;
  standard_id: string;
  section: string;
  text: string;
  score: number;
  uploaded?: boolean;
}

export interface ChatResponse {
  answer: string;
  blocked_by: string | null;
  note: string;
  disclaimer: string;
  redacted?: string[];
  query_used: string;
  sources: Source[];
  graph: GraphModel;
  charts: Charts;
  cached?: boolean;
}

export interface Turn {
  role: 'user' | 'assistant';
  content: string;
}

export interface LlmStatus {
  provider?: string;
  state: string;
  message: string;
}

export interface Health {
  ok: boolean;
  backend: string | null;
  note: string;
  llm: string | false;
  llm_status: LlmStatus | null;
  services: { documents?: string; history?: string; cache?: string; mongodb?: string; redis?: string };
  uploads_enabled: boolean;
}

export interface UploadedDoc {
  key: string;
  id: string;
  title: string;
  filename: string;
  pages: number;
  detected_number: string;
  uploaded_at: string;
  redacted: string[];
  sections: number;
  links: string[];
  chunks?: number;
}

export interface ConversationSummary {
  id: string;
  title: string;
  updated_at: number;
  messages: number;
}

export interface Conversation {
  id: string;
  title: string;
  updated_at: number;
  messages: { question: string; response: ChatResponse; at: number }[];
}
