// Keep something on screen for a short exit animation after it is closed, so it fades/slides out
// instead of vanishing. Returns whether to render it and whether it is on its way out.
import { useEffect, useState } from "react";
import { scrollBehavior } from "./motion";

export function useExit(open: boolean, ms = 180): { render: boolean; leaving: boolean } {
  const [render, setRender] = useState(open);
  useEffect(() => {
    if (open) {
      setRender(true);
      return;
    }
    const reduce = scrollBehavior() === "auto";
    const t = setTimeout(() => setRender(false), reduce ? 0 : ms);
    return () => clearTimeout(t);
  }, [open, ms]);
  return { render: open || render, leaving: !open && render };
}
