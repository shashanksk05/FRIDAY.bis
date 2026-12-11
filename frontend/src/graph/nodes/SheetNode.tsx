// One graph node. Hue = family, shape + icon = type, border/opacity = role (docs/10-frontend-plan.md §6).
import { memo } from "react";
import { Handle, Position, useViewportStore, type NodeProps, type Node } from "@xyflow/react";
import { BookText, FilePen, FlaskConical, List, Ruler, Scale, Tag } from "lucide-react";
import type { NodeLabel } from "@/api/types";
import { cn } from "@/lib/cn";
import { useApp } from "@/state/store";
import type { SheetData } from "../build";
import { FAM } from "../familyStyle";
import { useDimmed } from "../focus";
import { TYPE_NAME, splitRequirement } from "../model";

const ICON: Record<NodeLabel, typeof BookText | null> = {
  Standard: BookText,
  Grade: Tag,
  Requirement: Ruler,
  TestMethod: FlaskConical,
  Amendment: FilePen,
  Regulation: Scale,
  RegulationItem: List,
  Provision: null, // § glyph
};

function SheetNodeImpl({ id, data }: NodeProps<Node<SheetData, "sheet">>) {
  const selected = useApp((s) => s.graphSel?.id === id);
  const { node, family, isNumber } = data;
  const f = FAM[family];
  const dim = useDimmed(id);
  const far = useViewportStore((s) => s.transform[2] < 0.6);
  const hub = node.label === "Standard" || node.label === "Regulation" || !!data.farLabel;
  const role = node.role;
  const Icon = ICON[node.label];
  const superseded = (node.data as { status?: string }).status === "superseded";

  const ring =
    role === "named"
      ? "shadow-[0_0_0_2px_var(--color-paper),0_0_0_4px_var(--color-ink)]"
      : selected
        ? "shadow-[0_0_0_2px_var(--color-paper),0_0_0_3px_var(--color-ink)]"
        : "";
  const border = node.flagged
    ? "border border-dashed border-ink"
    : role === "cited"
      ? cn("border-2", f.solidBorder)
      : cn("border", f.border);

  const filled = node.label === "Standard" || node.label === "Regulation" || node.label === "Grade";
  const base = cn(
    "relative flex h-full w-full items-center gap-2 overflow-hidden px-3 text-left transition-opacity duration-150",
    filled ? f.fill : "bg-surface",
    node.label === "Grade" ? "rounded-[20px]" : "rounded-[4px]",
    node.label === "Amendment" && "[clip-path:polygon(0_0,calc(100%-12px)_0,100%_12px,100%_100%,0_100%)]",
    border,
    ring,
    node.flagged && "hatch",
    role === "context" && "opacity-60",
    dim && "opacity-[0.18]",
  );

  const kind = (
    <span className={cn("kicker flex items-center gap-1 !text-[10.5px] !leading-[14px]", f.text)}>
      {Icon ? <Icon aria-hidden className="size-3" strokeWidth={1.75} /> : <span aria-hidden className="font-serif text-[12px]">§</span>}
      {TYPE_NAME[node.label]}
      {superseded && <span className="ml-1 text-muted">· superseded</span>}
      {node.flagged && <span className="ml-1 text-ink">· unconfirmed</span>}
    </span>
  );

  // far out: small records are dots, hubs a solid block with a readable name beside it
  if (far && !hub) {
    return (
      <div className={cn("grid h-full w-full place-items-center transition-opacity", dim && "opacity-[0.18]")} title={`${TYPE_NAME[node.label]}: ${node.title}`}>
        <Handle type="target" position={Position.Left} isConnectable={false} />
        <span aria-hidden className={cn("far-dot rounded-full", f.solidBg, node.flagged && "outline-2 outline-dashed outline-ink")} />
        <span className="sr-only">{node.title}</span>
        <Handle type="source" position={Position.Right} isConnectable={false} />
      </div>
    );
  }
  if (far && hub) {
    const name = node.label === "Standard" ? (isNumber ?? node.title).replace(/:\d{4}$/, "") : node.title.replace(/\s*\(IS [^)]*\)$/, "").replace(/^IS [\d ()Part]+\s+(?=Amendment)/, "");
    return (
      <div className={cn("relative h-full w-full transition-opacity", dim && "opacity-[0.18]")} title={`${TYPE_NAME[node.label]}: ${node.title}`}>
        <Handle type="target" position={Position.Left} isConnectable={false} />
        <div className={cn("h-full w-full rounded-[6px] border-2", f.solidBorder, f.fill)} />
        <div className="far-label pointer-events-none absolute inset-y-0 left-2 flex items-center">
          <span className={cn("ident block max-w-[140px] truncate rounded-[4px] border bg-surface px-1.5 py-0.5 text-[12px] font-semibold whitespace-nowrap shadow-[0_1px_2px_rgb(0_0_0/0.08)]", f.border, f.text, superseded && "line-through")}>
            {name}
          </span>
        </div>
        <Handle type="source" position={Position.Right} isConnectable={false} />
      </div>
    );
  }

  let body: React.ReactNode;
  if (node.label === "Standard") {
    body = (
      <div className="min-w-0 flex-1">
        <div className="flex items-baseline justify-between gap-2">
          <span className={cn("ident text-[13px]", f.text, superseded && "line-through decoration-1")}>{isNumber ?? "Standard"}</span>
          {typeof node.hidden_children === "number" && node.hidden_children > 0 && (
            <span className="ident rounded-[2px] border border-rule-strong bg-surface px-1 text-[11px] text-muted" title={`${node.hidden_children} requirement lines; open to see them`}>
              +{node.hidden_children}
            </span>
          )}
        </div>
        <div className="mt-0.5 line-clamp-2 text-[12px] leading-[15px] text-ink">{node.title}</div>
      </div>
    );
  } else if (node.label === "Grade") {
    body = (
      <div className="min-w-0 flex-1 text-center">
        <span className={cn("ident text-[13px]", f.text)}>{node.title.replace(/\s*\(IS [^)]*\)$/, "")}</span>
      </div>
    );
  } else if (node.label === "Requirement") {
    const { name, limit } = splitRequirement(node.title);
    body = (
      <div className="min-w-0 flex-1">
        <div className="truncate text-[11.5px] leading-[15px] text-muted">{name}</div>
        <div className="ident truncate text-[13px] leading-[18px] text-ink">{limit || name}</div>
      </div>
    );
  } else {
    body = (
      <div className="min-w-0 flex-1">
        {kind}
        <div className={cn("text-[12px] leading-[15px] text-ink", node.label === "Regulation" ? "ident truncate" : "line-clamp-2")}>{node.title}</div>
      </div>
    );
  }

  return (
    <div className={base} title={`${TYPE_NAME[node.label]}: ${node.title}`}>
      <Handle type="target" position={Position.Left} isConnectable={false} />
      {node.label === "Standard" && <span aria-hidden className={cn("absolute inset-y-0 left-0 w-1", f.solidBg)} />}
      {body}
      {data.showQuestions && data.questions?.length ? (
        <span className="ident absolute top-1 right-1.5 rounded-full bg-brand-100 px-1.5 text-[10px] leading-[14px] font-medium text-brand">
          Q{data.questions.join("·")}
        </span>
      ) : null}
      <Handle type="source" position={Position.Right} isConnectable={false} />
    </div>
  );
}

export const SheetNode = memo(SheetNodeImpl);
