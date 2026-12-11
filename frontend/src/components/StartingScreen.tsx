// Shown while /api/health is not ok (startup takes 30–90 s) or after a 503.
import { Check } from "lucide-react";
import type { Health } from "@/api/types";
import { cn } from "@/lib/cn";

export function StartingScreen({ health, unreachable }: { health?: Health; unreachable: boolean }) {
  const items = [
    { label: "Graph database", ok: !!health?.neo4j },
    { label: "Knowledge graph", ok: !!health?.graph },
    { label: "Question checks and search models", ok: !!health?.ok },
  ];
  return (
    <main className="grid min-h-[calc(100vh-48px)] place-items-center p-8" data-testid="starting">
      <div className="w-full max-w-md rounded-[12px] border border-rule bg-surface p-6">
        <div className="kicker">Starting up</div>
        <h1 className="mt-1 text-title font-semibold text-ink" role="status" aria-live="polite">
          {unreachable ? "Waiting for FRIDAY's server…" : "FRIDAY is getting ready"}
        </h1>
        <p className="mt-1 text-ui text-muted">This usually takes under a minute and a half. The page opens by itself when everything is ready.</p>
        <ul className="mt-5 space-y-2.5">
          {items.map((it, i) => {
            const running = !it.ok && items.slice(0, i).every((x) => x.ok);
            return (
              <li key={it.label} className="flex items-center gap-3 text-ui">
                <span
                  aria-hidden
                  className={cn(
                    "grid size-[15px] place-items-center rounded-full border",
                    it.ok ? "border-brand bg-brand text-paper" : running ? "border-ink" : "border-rule-strong",
                  )}
                >
                  {it.ok ? <Check className="size-2.5" strokeWidth={3} /> : running ? <span className="size-[7px] animate-pulse-dot rounded-full bg-ink" /> : null}
                </span>
                <span className={it.ok || running ? "text-ink" : "text-muted"}>{it.label}</span>
                <span className="sr-only">{it.ok ? "ready" : "not ready yet"}</span>
              </li>
            );
          })}
        </ul>
        {health?.error && <p className="mt-5 border-t border-rule pt-3 text-meta text-muted">Last message from the server: {health.error}</p>}
      </div>
    </main>
  );
}
