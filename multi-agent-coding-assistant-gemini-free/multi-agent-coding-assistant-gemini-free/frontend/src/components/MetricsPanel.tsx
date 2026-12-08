import type { RunMetrics } from "../types";

interface Props {
  metrics: RunMetrics | null;
}

export default function MetricsPanel({ metrics }: Props) {
  const duration = metrics ? `${metrics.total_elapsed.toFixed(1)}s` : "--";
  const totalTokens = metrics ? metrics.total_input_tokens + metrics.total_output_tokens : null;
  const status = metrics ? (metrics.review_passed ? "PASS" : "NEEDS REVIEW") : "AWAITING RUN";

  return (
    <section aria-labelledby="metrics-title" className="metrics-bar">
      <h2 id="metrics-title" className="sr-only">Run metrics</h2>
      <article className="metric-pill">
        <span aria-hidden="true" className="metric-icon">◷</span>
        <div className="min-w-0">
          <p className="metric-label">Duration</p>
          <p className="metric-value">{duration}</p>
        </div>
      </article>
      <article className="metric-pill">
        <span aria-hidden="true" className="metric-icon">#</span>
        <div className="min-w-0">
          <p className="metric-label">Token usage</p>
          <p className="metric-value">{totalTokens === null ? "--" : totalTokens.toLocaleString()}</p>
          {metrics && <p className="metric-detail">{metrics.total_input_tokens.toLocaleString()} in / {metrics.total_output_tokens.toLocaleString()} out</p>}
        </div>
      </article>
      <article className="metric-pill" role="status" aria-live="polite">
        <span aria-hidden="true" className={`metric-icon ${metrics?.review_passed ? "metric-icon-pass" : ""}`}>{metrics ? (metrics.review_passed ? "✓" : "!") : "○"}</span>
        <div className="min-w-0">
          <p className="metric-label">Test status</p>
          <p className={`metric-value ${metrics ? (metrics.review_passed ? "text-[#9be7b7]" : "text-[#f2ca8c]") : ""}`}>{status}</p>
        </div>
      </article>
    </section>
  );
}
