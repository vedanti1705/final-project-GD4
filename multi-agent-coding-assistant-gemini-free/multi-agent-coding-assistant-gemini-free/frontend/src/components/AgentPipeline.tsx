import type { AgentName, NodeStatus, PipelineState } from "../types";

interface Props {
  pipeline: PipelineState;
}

interface NodeDef {
  id: AgentName;
  label: string;
  abbr: string;
}

const NODES: NodeDef[] = [
  { id: "analysis", label: "Requirements", abbr: "ANALYZE" },
  { id: "planner", label: "Planning", abbr: "PLAN" },
  { id: "architect", label: "Architecture", abbr: "ARCH" },
  { id: "coder", label: "Coder", abbr: "CODE" },
  { id: "reviewer", label: "Code Review", abbr: "REVIEW" },
  { id: "testing", label: "Testing", abbr: "TEST" },
  { id: "debugging", label: "Debugging", abbr: "DEBUG" },
  { id: "documentation", label: "Documentation", abbr: "DOCS" },
  { id: "deployment", label: "Deployment", abbr: "DEPLOY" },
  { id: "monitoring", label: "Monitoring", abbr: "MONITOR" },
];

function nodeClasses(status: NodeStatus): string {
  switch (status) {
    case "active":
      return "agent-card-active";
    case "done":
      return "agent-card-done";
    default:
      return "agent-card-waiting";
  }
}

function statusIcon(status: NodeStatus) {
  if (status === "active")
    return <span aria-hidden="true" className="status-icon status-icon-active">●</span>;
  if (status === "done")
    return <span aria-hidden="true" className="status-icon status-icon-done">✓</span>;
  return <span aria-hidden="true" className="status-icon status-icon-waiting">○</span>;
}

function statusLabel(status: NodeStatus): string {
  if (status === "active") return "Working";
  if (status === "done") return "Done";
  return "Pending";
}

function statusTextClass(status: NodeStatus): string {
  if (status === "active") return "text-[#8de2ad]";
  if (status === "done") return "text-[#d1c5ff]";
  return "text-[var(--muted)]";
}

export default function AgentPipeline({ pipeline }: Props) {
  return (
    <section aria-labelledby="workflow-title">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="eyebrow">THE DELIVERY TEAM</p>
          <h2 id="workflow-title" className="mt-1 text-lg font-semibold text-[var(--ink)]">Agent workflow</h2>
        </div>
        <div className="flex items-center gap-3 text-[11px] text-[var(--body)]" aria-label="Agent status key">
          <span className="flex items-center gap-1.5">{statusIcon("active")} Working</span>
          <span className="flex items-center gap-1.5">{statusIcon("waiting")} Pending</span>
          <span className="flex items-center gap-1.5">{statusIcon("done")} Done</span>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4 2xl:grid-cols-6">
        {NODES.map((node, index) => (
          <article
            key={node.id}
            role="status"
            aria-label={`${node.label}: ${statusLabel(pipeline[node.id])}`}
            className={`agent-card group flex min-h-[68px] items-center gap-3 rounded-lg border px-3 py-2 ${nodeClasses(pipeline[node.id])}`}
          >
            <span aria-hidden="true" className="w-5 shrink-0 text-[10px] font-semibold tabular-nums text-[var(--muted)]">{String(index + 1).padStart(2, "0")}</span>
            <div className="min-w-0 flex-1">
              <h3 className="truncate text-xs font-semibold text-[var(--ink)]">{node.label}</h3>
              <div className={`mt-1 flex items-center gap-1.5 text-[10px] font-medium ${statusTextClass(pipeline[node.id])}`}>
                {statusIcon(pipeline[node.id])}
                <span>{statusLabel(pipeline[node.id])}</span>
              </div>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
