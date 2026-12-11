// 48 px top bar on deep teal (D-101): wordmark, the two tabs (D-77) with the new-graph marker, History and
// New conversation. It continues into the hero on the Analyze tab.
import { History, Plus } from "lucide-react";
import { cn } from "@/lib/cn";
import { useApp, type Tab } from "@/state/store";

export function TopBar() {
  const tab = useApp((s) => s.tab);
  const setTab = useApp((s) => s.setTab);
  const unseen = useApp((s) => s.graphUnseen);
  const count = useApp((s) => s.answers.length);
  const setHistoryOpen = useApp((s) => s.setHistoryOpen);
  const newConversation = useApp((s) => s.newConversation);
  const goHome = useApp((s) => s.goHome);

  const tabBtn = (t: Tab, label: string, marker?: boolean) => (
    <button
      type="button"
      role="tab"
      id={`tab-${t}`}
      aria-selected={tab === t}
      onClick={() => setTab(t)}
      className={cn(
        "relative flex h-12 items-center gap-2 px-1 text-ui font-medium transition-colors duration-200 after:transition-opacity after:duration-200",
        tab === t ? "text-white after:absolute after:inset-x-0 after:bottom-0 after:h-[2px] after:bg-amber" : "text-white/70 hover:text-white",
      )}
    >
      {label}
      {marker && (
        <span className="flex items-center gap-1 rounded-full bg-amber px-2 text-[11px] leading-[18px] font-semibold text-ink">
          <span aria-hidden className="size-1.5 animate-pulse-dot rounded-full bg-ink" />
          New
          <span className="sr-only"> answer graph ready</span>
        </span>
      )}
    </button>
  );

  const ghost = "flex h-8 items-center gap-1.5 rounded-full border border-white/25 px-3 text-ui text-white hover:bg-white/10";
  return (
    <header className="on-dark sticky top-0 z-30 flex h-12 shrink-0 items-center gap-8 border-b border-white/10 bg-brand px-6">
      <button
        type="button"
        onClick={goHome}
        aria-label="FRIDAY home"
        title="Home"
        className="rounded-[4px] text-[17px] font-semibold tracking-[0.14em] text-white transition-opacity hover:opacity-80"
      >
        FRIDAY
      </button>
      <nav role="tablist" aria-label="Sections" className="flex items-center gap-6">
        {tabBtn("analyze", "Analyze")}
        {tabBtn("graph", "Knowledge Graph", unseen)}
      </nav>
      <div className="ml-auto flex items-center gap-2">
        <span className="mr-2 hidden text-[11px] text-white/60 xl:inline" title="A local demonstration. Not an official BIS product.">
          Local demo · not an official BIS service
        </span>
        <button type="button" onClick={() => setHistoryOpen(true)} className={ghost}>
          <History className="size-4" strokeWidth={1.75} aria-hidden />
          History
          {count > 0 && <span className="ident rounded-full bg-white/15 px-1.5 text-[11px]">{count}</span>}
        </button>
        <button type="button" onClick={() => void newConversation()} className={ghost}>
          <Plus className="size-4" strokeWidth={1.75} aria-hidden />
          New conversation
        </button>
      </div>
    </header>
  );
}
