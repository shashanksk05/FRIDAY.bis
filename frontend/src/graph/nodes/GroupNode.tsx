// A folded list of many similar records (order entries, rules, requirement lines): one card instead of a
// starburst of hundreds of nodes. Each row opens that record in the node panel.
import { memo } from "react";
import { Handle, Position, useViewportStore, type Node, type NodeProps } from "@xyflow/react";
import { cn } from "@/lib/cn";
import { useApp } from "@/state/store";
import type { GroupData } from "../build";
import { FAM } from "../familyStyle";
import { useDimmed } from "../focus";
import { GROUP_HEAD, GROUP_MAX_ROWS, GROUP_ROW } from "../model";

function GroupNodeImpl({ id, data }: NodeProps<Node<GroupData, "group">>) {
  const f = FAM[data.family];
  const dim = useDimmed(id);
  const select = useApp((s) => s.selectGraphNode);
  const selectedId = useApp((s) => s.graphSel?.id);
  // cards fold to a label only when far out (overview); an opened standard keeps its rows clickable
  const far = useViewportStore((s) => s.transform[2] < 0.42);
  let lastSection: string | undefined;
  if (far)
    return (
      <div className={cn("relative h-full w-full rounded-[6px] border-2 transition-opacity", f.border, f.fill, dim && "opacity-[0.18]")} title={`${data.title} · ${data.subtitle}`}>
        <Handle type="target" position={Position.Left} isConnectable={false} />
        <div className="far-label-center pointer-events-none absolute inset-0 grid place-items-center">
          <span className={cn("block max-w-[140px] truncate rounded-[4px] border bg-surface px-1.5 py-0.5 text-center text-[12px] leading-[15px] font-semibold whitespace-nowrap", f.border, f.text)}>
            {data.title}
          </span>
        </div>
        <Handle type="source" position={Position.Right} isConnectable={false} />
      </div>
    );
  return (
    <div className={cn("flex h-full w-full flex-col overflow-hidden rounded-[4px] border bg-surface transition-opacity", f.border, dim && "opacity-[0.18]")}>
      <Handle type="target" position={Position.Left} isConnectable={false} />
      <div className={cn("flex shrink-0 items-center justify-between gap-2 border-b px-3", f.fill, f.border)} style={{ height: GROUP_HEAD - 6 }}>
        {data.headId ? (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              select({ id: data.headId!, title: data.title });
            }}
            className={cn("ident truncate text-[13px] font-semibold underline decoration-1 underline-offset-2", f.text)}
            aria-label={`Open grade ${data.title}`}
            title={`Open grade ${data.title}`}
          >
            {data.title}
          </button>
        ) : (
          <span className={cn("truncate text-[12px] font-semibold", f.text)}>{data.title}</span>
        )}
        <span className="ident shrink-0 text-[11px] text-muted">{data.subtitle}</span>
      </div>
      <ul
        className="nowheel nodrag min-h-0 flex-1 overflow-y-auto py-1"
        style={{ maxHeight: GROUP_MAX_ROWS * GROUP_ROW + 10 }}
        aria-label={`${data.title}, ${data.rows.length} items`}
      >
        {data.rows.map((r) => {
          const head = r.section && r.section !== lastSection ? r.section : null;
          lastSection = r.section;
          return (
            <li key={r.id}>
              {head && <div className="kicker px-3 pt-1 !text-[10px] !leading-[14px]">{head}</div>}
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  select({ id: r.id, title: r.text });
                }}
                className={cn(
                  "flex w-full items-baseline gap-2 px-3 text-left text-[11.5px] hover:bg-sunk focus-visible:bg-sunk",
                  selectedId === r.id && "bg-sunk font-medium",
                )}
                style={{ minHeight: GROUP_ROW }}
              >
                <span className="min-w-0 flex-1 truncate text-ink">
                  {r.flagged && <span className="mr-1 text-muted" title="Unconfirmed">◌</span>}
                  {r.text}
                </span>
                {r.sub && <span className="ident shrink-0 text-[11px] text-muted">{r.sub}</span>}
              </button>
            </li>
          );
        })}
      </ul>
      <Handle type="source" position={Position.Right} isConnectable={false} />
    </div>
  );
}

export const GroupNode = memo(GroupNodeImpl);
