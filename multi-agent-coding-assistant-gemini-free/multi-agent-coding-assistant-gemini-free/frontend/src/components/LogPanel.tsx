import { useEffect, useRef, useState } from "react";
import type { LogEntry } from "../types";

interface Props {
  logs: LogEntry[];
  isRunning: boolean;
}

const AGENT_COLOR: Record<string, string> = {
  analysis: "#72d8a0",
  planner: "#76c5dd",
  architect: "#c3a7ff",
  coder: "#72d8a0",
  reviewer: "#f0c47a",
  testing: "#f0c47a",
  debugging: "#ff9c8b",
  documentation: "#76c5dd",
  deployment: "#a9bce0",
  monitoring: "#72d8a0",
  assistant: "#c3a7ff",
};

const AGENT_LABEL: Record<string, string> = {
  analysis: "Requirements",
  planner: "Planning",
  architect: "Architecture",
  coder: "Code generation",
  reviewer: "Code review",
  testing: "Testing",
  debugging: "Debugging",
  documentation: "Documentation",
  deployment: "Deployment prep",
  monitoring: "Monitoring",
  assistant: "Assistant",
};

function formatTime(ts: number): string {
  return new Date(ts).toLocaleTimeString([], { hour12: false });
}

export default function LogPanel({ logs, isRunning }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const [filter, setFilter] = useState<"all" | "decision" | "error">("all");
  const [search, setSearch] = useState("");
  const [autoScroll, setAutoScroll] = useState(true);

  useEffect(() => {
    if (autoScroll) bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [logs, autoScroll, filter, search]);

  const visibleLogs = logs.filter((entry) => {
    const matchesFilter = filter === "all" || entry.category === filter;
    const matchesSearch = `${entry.agent} ${entry.output}`.toLowerCase().includes(search.trim().toLowerCase());
    return matchesFilter && matchesSearch;
  });

  const filters = [
    { id: "all", label: "All", count: logs.length },
    { id: "decision", label: "Decisions", count: logs.filter((entry) => entry.category === "decision").length },
    { id: "error", label: "Errors", count: logs.filter((entry) => entry.category === "error").length },
  ] as const;

  return (
    <section className="surface-panel flex min-h-[520px] min-w-0 flex-col overflow-hidden" aria-labelledby="log-title">
      <div className="flex-none border-b border-[var(--line)] px-4 pt-3 sm:px-5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="eyebrow">LIVE ACTIVITY</p>
            <h2 id="log-title" className="mt-0.5 text-sm font-semibold text-[var(--ink)]">Agent log</h2>
          </div>
          <span role="status" className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[10px] font-medium ${isRunning ? "border-[#24533d] bg-[#11251b] text-[#8de2ad]" : "border-[var(--line)] bg-[#111416] text-[var(--body)]"}`}>
            <span aria-hidden="true">{isRunning ? "●" : "○"}</span>
            {isRunning ? "Working" : `${logs.length} ${logs.length === 1 ? "event" : "events"}`}
          </span>
        </div>
        <div className="sticky top-0 z-10 mt-3 flex flex-wrap items-center gap-2 border-t border-[var(--line)] bg-[var(--surface)] py-2.5">
          <div role="tablist" aria-label="Filter agent logs" className="flex items-center gap-1">
            {filters.map((item) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={filter === item.id}
                aria-controls="agent-log-list"
                tabIndex={filter === item.id ? 0 : -1}
                onClick={() => setFilter(item.id)}
                onKeyDown={(event) => {
                  const current = filters.findIndex((candidate) => candidate.id === item.id);
                  let next = current;
                  if (event.key === "ArrowRight") next = (current + 1) % filters.length;
                  else if (event.key === "ArrowLeft") next = (current - 1 + filters.length) % filters.length;
                  else if (event.key === "Home") next = 0;
                  else if (event.key === "End") next = filters.length - 1;
                  else return;
                  event.preventDefault();
                  setFilter(filters[next].id);
                  event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>("[role='tab']")[next]?.focus();
                }}
                className="log-filter"
              >
                {item.label}<span className="ml-1.5 tabular-nums opacity-70">{item.count}</span>
              </button>
            ))}
          </div>
          <label className="sr-only" htmlFor="log-search">Search agent logs</label>
          <input
            id="log-search"
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search logs"
            className="log-search ml-auto"
          />
          <button
            type="button"
            aria-pressed={autoScroll}
            aria-label={autoScroll ? "Disable automatic log scrolling" : "Enable automatic log scrolling"}
            title={autoScroll ? "Auto-scroll on" : "Auto-scroll off"}
            onClick={() => setAutoScroll((value) => !value)}
            className={`scroll-lock ${autoScroll ? "scroll-lock-on" : ""}`}
          >
            <span aria-hidden="true">{autoScroll ? "↓" : "Ⅱ"}</span>
            <span>Auto-scroll</span>
          </button>
        </div>
      </div>

      <div
        id="agent-log-list"
        role="log"
        aria-label="Streaming agent output"
        aria-live="polite"
        aria-relevant="additions"
        aria-atomic="false"
        className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3 sm:p-4"
      >
        {visibleLogs.length === 0 && logs.length === 0 && !isRunning && (
          <div className="empty-state">
            <span className="empty-mark" aria-hidden="true">›_</span>
            <p className="text-sm font-medium text-[var(--ink)]">Ready for your next run.</p>
            <p className="mt-1 max-w-xs text-xs leading-relaxed text-[var(--body)]">Agent output and decisions will stream here.</p>
          </div>
        )}

        {visibleLogs.length === 0 && (logs.length > 0 || isRunning) && (
          <p className="px-2 py-4 text-xs text-[var(--body)]" role="status">
            {isRunning && logs.length === 0 ? "Waiting for the first agent update…" : "No log entries match this filter."}
          </p>
        )}

        {visibleLogs.map((entry, i) => (
          <article key={`${entry.timestamp}-${i}`} className={`log-entry ${entry.category === "error" ? "log-entry-error" : ""}`}>
            <div className="mb-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-[10px]">
              <span aria-hidden="true" className="font-bold" style={{ color: entry.category === "error" ? "#ff8c8c" : AGENT_COLOR[entry.agent] ?? "#c8d0d5" }}>
                {entry.category === "error" ? "!" : entry.category === "decision" ? "◆" : "●"}
              </span>
              <span className="font-semibold text-[var(--ink)]">{AGENT_LABEL[entry.agent] ?? entry.agent}</span>
              <span className="text-[var(--muted)]">{formatTime(entry.timestamp)}</span>
              {entry.category && entry.category !== "activity" && (
                <span className={`ml-auto rounded px-1.5 py-0.5 font-medium ${entry.category === "error" ? "bg-[#351719] text-[#ffaaaa]" : "bg-[#211d32] text-[#d0bcff]"}`}>
                  {entry.category === "error" ? "Error" : "Decision"}
                </span>
              )}
            </div>
            <pre className="m-0 whitespace-pre-wrap break-words font-mono text-[11px] leading-relaxed text-[var(--body)]">{entry.output}</pre>
          </article>
        ))}

        <div ref={bottomRef} aria-hidden="true" />
      </div>
    </section>
  );
}
