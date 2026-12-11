import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

// Teach tailwind-merge our custom font sizes, so "text-meta" and "text-ink" are not treated as the same kind.
const twMerge = extendTailwindMerge({
  extend: { theme: { text: ["label", "meta", "ui", "prose", "title", "verdict", "display"] } },
});

export const cn = (...v: ClassValue[]) => twMerge(clsx(v));
