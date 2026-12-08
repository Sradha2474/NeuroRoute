import {
  BarChart3,
  History,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  SquarePen,
  X,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { ExecutionSummary } from "../../types/execution";
import { formatCost, formatDuration, formatLabel } from "../../utils/formatters";
import { filterHistoryItems, groupHistoryByTime } from "../../utils/historyGrouping";

interface HistorySidebarProps {
  items: ExecutionSummary[];
  total: number;
  activeId: string | null;
  collapsed: boolean;
  mobileOpen: boolean;
  loadingHistory: boolean;
  onToggleCollapse: () => void;
  onCloseMobile: () => void;
  onNewQuery: () => void;
  onSelect: (executionId: string) => void;
}

function statusDotClass(item: ExecutionSummary): string {
  if (item.status === "failed" || item.verification_status === "failed") return "bg-bad";
  if (item.verification_status === "passed") return "bg-good";
  return "bg-warn";
}

function SidebarContent({
  items,
  total,
  activeId,
  loadingHistory,
  onCollapseOrClose,
  isMobile,
  onNewQuery,
  onSelect,
}: {
  items: ExecutionSummary[];
  total: number;
  activeId: string | null;
  loadingHistory: boolean;
  onCollapseOrClose: () => void;
  isMobile: boolean;
  onNewQuery: () => void;
  onSelect: (executionId: string) => void;
}) {
  const [search, setSearch] = useState("");
  const filtered = useMemo(() => filterHistoryItems(items, search), [items, search]);
  const groups = useMemo(() => groupHistoryByTime(filtered), [filtered]);

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between px-3 pt-3.5 pb-2">
        <div className="flex items-center gap-2 text-xs font-semibold tracking-wide text-muted uppercase">
          <History className="size-3.5 text-accent" />
          <span>Search History</span>
        </div>
        <button
          type="button"
          onClick={onCollapseOrClose}
          title={isMobile ? "Close history sidebar" : "Collapse sidebar"}
          className="flex size-7 cursor-pointer items-center justify-center rounded-lg text-muted transition-colors hover:bg-raised hover:text-ink"
        >
          {isMobile ? <X className="size-4" /> : <PanelLeftClose className="size-4" />}
        </button>
      </div>

      <div className="space-y-2.5 px-3 pb-3">
        <button
          type="button"
          onClick={onNewQuery}
          className="flex w-full cursor-pointer items-center gap-2.5 rounded-xl border border-accent/35 bg-accent/12 px-3.5 py-2.5 text-sm font-medium text-ink transition-all hover:border-accent/60 hover:bg-accent/20"
        >
          <SquarePen className="size-4 text-accent" />
          <span>New query</span>
        </button>

        <div className="relative">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-3.5 -translate-y-1/2 text-muted/70" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search past queries…"
            aria-label="Search past queries"
            className="w-full rounded-lg border border-line bg-canvas/80 py-1.5 pr-7 pl-8 text-xs text-ink placeholder:text-muted/60 outline-none transition-colors focus:border-accent/50"
          />
          {search && (
            <button
              type="button"
              onClick={() => setSearch("")}
              aria-label="Clear search"
              className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer text-muted hover:text-ink"
            >
              <X className="size-3.5" />
            </button>
          )}
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-2.5 pb-4">
        {loadingHistory && items.length === 0 ? (
          <p className="px-2.5 py-4 text-xs text-muted">Loading recent queries…</p>
        ) : groups.length === 0 ? (
          <p className="px-2.5 py-4 text-xs text-muted">
            {search.trim()
              ? "No matching queries found."
              : "Your previous searches will appear here."}
          </p>
        ) : (
          groups.map((group) => (
            <section key={group.label} className="space-y-1">
              <h3 className="px-2.5 text-[11px] font-semibold tracking-wider text-muted/75 uppercase">
                {group.label}
              </h3>
              <ul className="space-y-0.5">
                {group.items.map((item) => {
                  const isActive = item.execution_id === activeId;
                  return (
                    <li key={item.execution_id}>
                      <button
                        type="button"
                        onClick={() => onSelect(item.execution_id)}
                        title={item.query}
                        className={`group w-full cursor-pointer rounded-xl border px-2.5 py-2 text-left transition-colors ${
                          isActive
                            ? "border-accent/35 bg-accent/12 text-ink"
                            : "border-transparent text-muted hover:bg-raised/85 hover:text-ink"
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <span
                            className={`size-1.5 shrink-0 rounded-full ${statusDotClass(item)}`}
                          />
                          <span className="truncate text-[13px] font-medium text-ink/95">
                            {item.query}
                          </span>
                        </div>
                        <div className="mt-1 flex items-center justify-between gap-2 pl-3.5 text-[11px] text-muted/80">
                          <span className="truncate">{formatLabel(item.task_category)}</span>
                          <span className="shrink-0 font-mono">
                            {item.escalation_count > 0 && (
                              <span className="mr-1.5 text-warn">R{item.escalation_count + 1}</span>
                            )}
                            {formatCost(item.cost_usd)} · {formatDuration(item.execution_time_ms)}
                          </span>
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))
        )}
      </div>

      <div className="flex items-center justify-between border-t border-line px-3 py-2.5 text-[11px] text-muted">
        <span>
          {total} saved {total === 1 ? "run" : "runs"}
        </span>
        <div className="flex items-center gap-2.5">
          <Link to="/benchmarks" className="inline-flex items-center gap-1 hover:text-accent">
            <BarChart3 className="size-3" /> Arena
          </Link>
          <Link to="/history" className="hover:text-accent">
            All →
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function HistorySidebar({
  items,
  total,
  activeId,
  collapsed,
  mobileOpen,
  loadingHistory,
  onToggleCollapse,
  onCloseMobile,
  onNewQuery,
  onSelect,
}: HistorySidebarProps) {
  return (
    <>
      {/* Desktop rail */}
      <aside
        aria-label="Recent searches"
        className={`hidden shrink-0 border-r border-line bg-panel/65 transition-[width] duration-200 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col ${
          collapsed ? "w-14 items-center py-3.5" : "w-72"
        }`}
      >
        {collapsed ? (
          <div className="flex flex-col items-center gap-3">
            <button
              type="button"
              onClick={onToggleCollapse}
              title="Expand search history"
              className="flex size-9 cursor-pointer items-center justify-center rounded-xl text-muted transition-colors hover:bg-raised hover:text-ink"
            >
              <PanelLeftOpen className="size-4" />
            </button>
            <button
              type="button"
              onClick={onNewQuery}
              title="New query"
              className="flex size-9 cursor-pointer items-center justify-center rounded-xl border border-accent/35 bg-accent/12 text-accent transition-colors hover:bg-accent/20"
            >
              <SquarePen className="size-4" />
            </button>
          </div>
        ) : (
          <SidebarContent
            items={items}
            total={total}
            activeId={activeId}
            loadingHistory={loadingHistory}
            onCollapseOrClose={onToggleCollapse}
            isMobile={false}
            onNewQuery={onNewQuery}
            onSelect={onSelect}
          />
        )}
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside
            aria-label="Recent searches"
            className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-r border-line bg-panel shadow-2xl"
          >
            <SidebarContent
              items={items}
              total={total}
              activeId={activeId}
              loadingHistory={loadingHistory}
              onCollapseOrClose={onCloseMobile}
              isMobile
              onNewQuery={() => {
                onNewQuery();
                onCloseMobile();
              }}
              onSelect={(id) => {
                onSelect(id);
                onCloseMobile();
              }}
            />
          </aside>
        </div>
      )}
    </>
  );
}
