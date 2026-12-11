// Example questions that steer users to what FRIDAY covers well: cement, steel, gold.
import { useApp } from "@/state/store";
import { cn } from "@/lib/cn";
import { FAM } from "@/graph/familyStyle";
import type { Family } from "@/graph/model";

export const EXAMPLES: { family: Family; title: string; questions: string[] }[] = [
  {
    family: "cement",
    title: "Cement",
    questions: ["What should I check on a bag of OPC 53 grade cement?", "Is PPC as strong as OPC for a house slab?"],
  },
  {
    family: "steel",
    title: "TMT bars and steel",
    questions: ["Is Fe 500D better than Fe 500?", "What is the minimum yield strength of Fe 550D TMT bars?"],
  },
  {
    family: "gold",
    title: "Gold hallmarking",
    questions: ["Is hallmarking compulsory for 1 gram earrings?", "What marks should a 22 karat gold chain have?"],
  },
];

export function Examples({ compact }: { compact?: boolean }) {
  const submit = useApp((s) => s.submit);
  const busy = useApp((s) => s.ask.phase === "sending" || s.ask.phase === "queued" || s.ask.phase === "streaming");
  return (
    <div className={cn("grid gap-4", compact ? "mt-3 grid-cols-3" : "grid-cols-3")}>
      {EXAMPLES.map((g) => (
        <section key={g.family} aria-label={g.title}>
          <h3 className={cn("mb-1.5 flex items-center gap-1.5 text-meta font-medium", FAM[g.family].text)}>
            <span aria-hidden className={cn("size-2 rounded-[1px]", FAM[g.family].solidBg)} />
            {g.title}
          </h3>
          <ul className="space-y-1">
            {g.questions.slice(0, compact ? 1 : 2).map((q) => (
              <li key={q}>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void submit(q)}
                  className="w-full rounded-[4px] border border-rule bg-surface px-3 py-2 text-left text-ui text-ink hover:border-control disabled:opacity-50"
                >
                  {q}
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
