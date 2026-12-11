// Literal Tailwind classes per family (Tailwind only generates classes it can see written out).
import type { Family } from "./model";

export const FAM: Record<Family, { fill: string; border: string; solidBorder: string; solidBg: string; text: string; stroke: string }> = {
  cement: { fill: "bg-cement-fill", border: "border-cement-border", solidBorder: "border-cement-solid", solidBg: "bg-cement-solid", text: "text-cement-text", stroke: "var(--color-cement-solid)" },
  steel: { fill: "bg-steel-fill", border: "border-steel-border", solidBorder: "border-steel-solid", solidBg: "bg-steel-solid", text: "text-steel-text", stroke: "var(--color-steel-solid)" },
  gold: { fill: "bg-gold-fill", border: "border-gold-border", solidBorder: "border-gold-solid", solidBg: "bg-gold-solid", text: "text-gold-text", stroke: "var(--color-gold-solid)" },
  law: { fill: "bg-law-fill", border: "border-law-border", solidBorder: "border-law-solid", solidBg: "bg-law-solid", text: "text-law-text", stroke: "var(--color-law-solid)" },
  other: { fill: "bg-other-fill", border: "border-other-border", solidBorder: "border-other-solid", solidBg: "bg-other-solid", text: "text-other-text", stroke: "var(--color-other-solid)" },
};
