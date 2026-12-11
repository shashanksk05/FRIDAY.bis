// A segmented switch (radio group look-alike) for 2–4 views.
import { cn } from "@/lib/cn";

export function Segmented<T extends string>({
  value,
  onChange,
  options,
  label,
}: {
  value: T;
  onChange: (v: T) => void;
  options: { value: T; label: string; disabled?: boolean }[];
  label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex h-8 rounded-[4px] border border-control bg-surface p-0.5">
      {options.map((o) => {
        const on = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={on}
            disabled={o.disabled}
            onClick={() => onChange(o.value)}
            className={cn(
              "rounded-[3px] px-3 text-ui font-medium transition-colors",
              on ? "bg-brand text-paper" : "text-ink hover:bg-sunk",
              o.disabled && "cursor-not-allowed text-muted/60 hover:bg-transparent",
            )}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
