// Edges: thin grey; the answer path in ink; label only on the path, on hover, or when zoomed in.
// "replaced by" dashed; "postpones" dash-dot with its date window.
import { memo } from "react";
import { BaseEdge, EdgeLabelRenderer, getBezierPath, useViewportStore, type EdgeProps } from "@xyflow/react";
import { cn } from "@/lib/cn";
import type { FEdge } from "./build";
import { useFocus } from "./focus";

function SheetEdgeImpl({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data }: EdgeProps<FEdge>) {
  const [path, lx, ly] = getBezierPath({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition });
  const dim = useFocus((s) => s.focus !== null && !s.focus.has(id));
  const lit = useFocus((s) => s.hovered !== null && s.focus?.has(id) === true);
  const near = useViewportStore((s) => s.transform[2] >= 1);
  if (!data) return null;
  const strong = data.highlight || lit;
  const dash = data.label === "replaced by" ? "6 4" : data.label === "postpones" ? "8 3 2 3" : undefined;
  const showLabel = !dim && (lit || data.highlight || near);
  const window = data.label === "postpones" && data.props?.valid_until ? ` until ${data.props.valid_until}` : "";
  const text = `${data.label}${window}${data.count > 1 ? ` ×${data.count}` : ""}`;
  return (
    <>
      <BaseEdge
        id={id}
        path={path}
        style={{
          stroke: strong ? "var(--color-ink)" : "#b9b2a8",
          strokeWidth: strong ? 1.75 : 1,
          strokeDasharray: dash,
          opacity: dim ? 0.12 : 1,
          transition: "opacity 150ms",
        }}
      />
      {showLabel && (
        <EdgeLabelRenderer>
          <div
            className={cn(
              "nodrag nopan pointer-events-none absolute rounded-[2px] border border-rule bg-surface/95 px-1.5 text-[11px] leading-[16px] text-muted",
              strong && "text-ink",
            )}
            style={{ transform: `translate(-50%, -50%) translate(${lx}px, ${ly}px)` }}
          >
            {text}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}

export const SheetEdge = memo(SheetEdgeImpl);
