/** "smooth" unless the user asked for reduced motion (WCAG 2.3.3; also keeps test screenshots stable). */
export const scrollBehavior = (): ScrollBehavior =>
  typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
