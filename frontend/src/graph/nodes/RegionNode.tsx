// Background area for one family in the overview (spatial region is the strongest grouping cue).
import { memo } from "react";
import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import { cn } from "@/lib/cn";
import type { RegionData } from "../build";
import { FAM } from "../familyStyle";

function RegionNodeImpl({ data }: NodeProps<Node<RegionData, "region">>) {
  const f = FAM[data.family];
  return (
    <div className="pointer-events-none h-full w-full rounded-[6px] border border-rule bg-surface/60">
      <Handle type="target" position={Position.Left} isConnectable={false} />
      <div className="region-title flex items-center gap-2 px-7 pt-4">
        <span aria-hidden className={cn("size-3.5 rounded-[2px]", f.solidBg)} />
        <span className={cn("text-[22px] font-semibold", f.text)}>{data.title}</span>
        <span className="ident text-[14px] text-muted">{data.count} {data.unit ?? "shown"}</span>
      </div>
    </div>
  );
}

export const RegionNode = memo(RegionNodeImpl);
