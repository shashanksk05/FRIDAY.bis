// Read-only details of one record (D-78): what it is, why it's in this answer, its stored values and its
// source document. Used by the Analyze source panel and the graph node panel. Never shows original_text (D-65)
// or any score.
import { useQuery } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import { api, ApiError } from "@/api/client";
import type { GraphNode, NodeLabel, SourceRef } from "@/api/types";
import { cn } from "@/lib/cn";
import { FAM } from "@/graph/familyStyle";
import { FAMILY_NAME, HIDDEN_FIELDS, TYPE_NAME, descriptionOf, formatValue, humanise, isNumberOf, type Family } from "@/graph/model";

export function sourceLine(s: SourceRef | null | undefined): { doc: string; page?: string; clause?: string; table?: string } | null {
  if (!s) return null;
  const doc = (s.file ?? s.source_id ?? "").replace(/^src:/, "").replace(/\.pdf$/i, "");
  return {
    doc,
    page: s.page != null && s.page !== "" ? String(s.page) : undefined,
    clause: s.clause ?? undefined,
    table: s.table ?? undefined,
  };
}

const KIND: Record<string, string> = { standard: "Standard", amendment: "Amendment", order: "Order", act: "Act", rules: "Rules", regulation: "Regulations", guideline: "Guidelines", brief: "Brief", notification: "Notification" };

export function SourceBlock({ source }: { source: SourceRef | null | undefined }) {
  const s = sourceLine(source);
  if (!s) return <p className="text-meta text-muted">No source document is stored for this record.</p>;
  return (
    <dl className="grid grid-cols-[88px_1fr] gap-x-3 gap-y-1.5 text-meta">
      <dt className="text-muted">Document</dt>
      <dd className="flex min-w-0 items-start gap-1.5">
        <FileText aria-hidden className="mt-0.5 size-3.5 shrink-0 text-muted" strokeWidth={1.75} />
        <span className="ident break-all">{s.doc}</span>
      </dd>
      {source?.kind && (
        <>
          <dt className="text-muted">Type</dt>
          <dd>{KIND[source.kind] ?? source.kind}</dd>
        </>
      )}
      {s.page && (
        <>
          <dt className="text-muted">Page</dt>
          <dd className="ident">
            {s.page}
            {source?.pages ? <span className="text-muted"> of {Math.round(source.pages)}</span> : null}
          </dd>
        </>
      )}
      {s.clause && (
        <>
          <dt className="text-muted">Clause</dt>
          <dd className="ident">{s.clause}</dd>
        </>
      )}
      {s.table && (
        <>
          <dt className="text-muted">Table</dt>
          <dd className="ident">{s.table}</dd>
        </>
      )}
    </dl>
  );
}

export function TypeTag({ label, family }: { label: NodeLabel; family: Family }) {
  const f = FAM[family];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-[2px] border px-1.5 text-label font-medium", f.fill, f.border, f.text)}>
      <span aria-hidden className={cn("size-1.5 rounded-[1px]", f.solidBg)} />
      {TYPE_NAME[label]} · {FAMILY_NAME[family]}
    </span>
  );
}

export function UnconfirmedBadge({ className }: { className?: string }) {
  return (
    <span className={cn("hatch inline-flex items-center rounded-[2px] border border-dashed border-ink px-1.5 text-[11px] font-medium tracking-[0.04em] text-ink uppercase", className)}>
      Unconfirmed
    </span>
  );
}

const NEIGHBOUR_NAME: Record<string, [string, string]> = {
  Standard: ["standard", "standards"],
  Grade: ["grade", "grades"],
  Requirement: ["requirement line", "requirement lines"],
  TestMethod: ["test method", "test methods"],
  Amendment: ["amendment", "amendments"],
  Regulation: ["act or order", "acts and orders"],
  RegulationItem: ["order entry", "order entries"],
  Provision: ["rule", "rules"],
};

export function RecordDetails({
  id,
  family,
  viewNode,
  fallbackTitle,
  actions,
}: {
  id: string;
  family: Family;
  viewNode?: GraphNode; // the node as the answer/session graph has it: carries `why`
  fallbackTitle?: string;
  actions?: React.ReactNode;
}) {
  const q = useQuery({ queryKey: ["node", id], queryFn: () => api.node(id), staleTime: Infinity, retry: 1 });
  const n = q.data;
  const why = viewNode?.why?.length ? viewNode.why : (n?.why ?? []);
  const label = (n?.label ?? viewNode?.label) as NodeLabel | undefined;
  const title = n?.title ?? viewNode?.title ?? fallbackTitle ?? id;
  const data = (n?.data ?? {}) as Record<string, unknown>;
  const desc = descriptionOf(data);
  const officialTitle = typeof data.title === "string" && data.title !== title ? data.title : null;
  const isNo = n ? isNumberOf(n) : viewNode ? isNumberOf(viewNode) : null;
  const fields = Object.entries(data).filter(([k, v]) => !HIDDEN_FIELDS.has(k) && v !== null && v !== "" && !(Array.isArray(v) && !v.length));
  const flagged = n?.flagged ?? viewNode?.flagged;

  return (
    <div className="space-y-5">
      <header className="space-y-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {label && <TypeTag label={label} family={family} />}
          {flagged && <UnconfirmedBadge />}
        </div>
        {isNo && label === "Standard" && <div className="ident text-meta text-muted">{isNo}</div>}
        <h2 className="text-title font-semibold text-ink">{title}</h2>
        {officialTitle && <p className="text-meta text-muted">{officialTitle}</p>}
        {desc && <p className="text-ui text-ink">{desc}</p>}
      </header>

      {why.length > 0 && (
        <section aria-labelledby={`why-${id}`}>
          <h3 id={`why-${id}`} className="kicker mb-1.5">Why it's in this answer</h3>
          <ul className="space-y-1 text-ui">
            {why.map((w, i) => (
              <li key={i} className="flex gap-2">
                <span aria-hidden className="mt-[7px] size-1 shrink-0 rounded-full bg-ink" />
                <span>{w.charAt(0).toUpperCase() + w.slice(1)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {q.isLoading && <p className="text-meta text-muted" role="status">Loading the stored values…</p>}
      {q.isError && (
        <p className="text-meta text-muted" role="status">
          {q.error instanceof ApiError && q.error.status === 404 ? "This record is no longer in the data." : "Couldn't load the stored values. Try again in a moment."}
        </p>
      )}

      {fields.length > 0 && (
        <section aria-labelledby={`vals-${id}`}>
          <h3 id={`vals-${id}`} className="kicker mb-1.5">Stored values</h3>
          <dl className="grid grid-cols-[minmax(96px,auto)_1fr] gap-x-3 gap-y-1.5 border-t border-rule pt-2 text-meta">
            {fields.map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="text-muted">{humanise(k)}</dt>
                <dd className={cn(typeof v === "number" || /^[\d.]+$/.test(String(v)) || k === "code" || k === "number" ? "ident" : "")}>{formatValue(k, v)}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      {flagged && typeof data.review_note === "string" && (
        <section>
          <h3 className="kicker mb-1.5">Why it's unconfirmed</h3>
          <p className="text-meta text-ink">{data.review_note}</p>
        </section>
      )}

      <section aria-labelledby={`src-${id}`}>
        <h3 id={`src-${id}`} className="kicker mb-1.5">Source document</h3>
        <SourceBlock source={n?.source ?? viewNode?.source} />
      </section>

      {n?.neighbours && Object.keys(n.neighbours).length > 0 && (
        <section>
          <h3 className="kicker mb-1.5">Connected to</h3>
          <p className="text-meta text-ink">
            {Object.entries(n.neighbours)
              .map(([k, c]) => `${c} ${NEIGHBOUR_NAME[k]?.[c === 1 ? 0 : 1] ?? k}`)
              .join(" · ")}
          </p>
        </section>
      )}
      {actions}
    </div>
  );
}
