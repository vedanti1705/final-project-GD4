import { useState, useEffect } from "react";
import AgentPipeline from "./components/AgentPipeline";
import FileExplorer from "./components/FileExplorer";
import LogPanel from "./components/LogPanel";
import MetricsPanel from "./components/MetricsPanel";
import AuthScreen, { type AuthSession } from "./components/AuthScreen";
import {
  isAgentName,
  type AgentName,
  type LogEntry,
  type PipelineState,
  type RunMetrics,
  type SSEEvent,
} from "./types";


const INITIAL_PIPELINE: PipelineState = {
  analysis: "waiting",
  planner: "waiting",
  architect: "waiting",
  coder: "waiting",
  reviewer: "waiting",
  testing: "waiting",
  debugging: "waiting",
  documentation: "waiting",
  deployment: "waiting",
  monitoring: "waiting",
  assistant: "waiting",
};
const API_URL = "http://localhost:8000";
const AUTH_STORAGE_KEY = "multi-agent-assistant-session";

export default function App() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [isAuthLoading, setIsAuthLoading] = useState(true);
  const [prompt, setPrompt] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [pipeline, setPipeline] = useState<PipelineState>(INITIAL_PIPELINE);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [files, setFiles] = useState<Record<string, string>>({});
  const [metrics, setMetrics] = useState<RunMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!token) {
      setIsAuthLoading(false);
      return;
    }

    let isCurrent = true;
    fetch(`${API_URL}/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then(async (response) => {
        if (!response.ok) throw new Error("Session expired");
        const data = await response.json();
        if (isCurrent) setSession({ token, user: data.user });
      })
      .catch(() => localStorage.removeItem(AUTH_STORAGE_KEY))
      .finally(() => {
        if (isCurrent) setIsAuthLoading(false);
      });

    return () => {
      isCurrent = false;
    };
  }, []);

  useEffect(() => {
    let attempts = 0;
    const check = () => {
      fetch(`${API_URL}/health`)
        .then((r) => r.json())
        .then((data) => {
          if (data.missing_keys?.length > 0) {
            setError(`Missing environment variables: ${data.missing_keys.join(", ")}`);
          }
        })
        .catch(() => {
          attempts++;
          if (attempts < 10) {
            setTimeout(check, 1500);
          } else {
            setError("Backend not reachable — is the server running?");
          }
        });
    };
    check();
  }, []);

  function handleAuthenticated(nextSession: AuthSession) {
    localStorage.setItem(AUTH_STORAGE_KEY, nextSession.token);
    setSession(nextSession);
  }

  function clearSession() {
    localStorage.removeItem(AUTH_STORAGE_KEY);
    setSession(null);
  }

  async function handleLogout() {
    if (!session) return;
    try {
      await fetch(`${API_URL}/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${session.token}` },
      }).catch(() => undefined);
    } finally {
      clearSession();
    }
  }

  function processEvent(event: SSEEvent) {
    switch (event.type) {
      case "agent_start": {
        if (!isAgentName(event.agent)) break;
        const agent = event.agent;
        if (agent === "coder") {
          setPipeline((prev) => ({
            ...prev,
            coder: "active",
            reviewer: "waiting",
            testing: "waiting",
            debugging: "waiting",
            documentation: "waiting",
            deployment: "waiting",
            monitoring: "waiting",
          }));
        } else {
          setPipeline((prev) => ({ ...prev, [agent]: "active" }));
        }
        break;
      }
      case "agent_done": {
        if (!isAgentName(event.agent)) break;
        const agent = event.agent;
        setPipeline((prev) => ({ ...prev, [agent]: "done" }));
        if (event.output) {
          setLogs((prev) => [
            ...prev,
            {
              agent,
              output: event.output,
              timestamp: Date.now(),
              category: agent === "reviewer" || agent === "testing" ? "decision" : "activity",
            },
          ]);
        }
        break;
      }
      case "files":
        setFiles(event.files);
        break;
      case "metrics":
        if (event.metrics) setMetrics(event.metrics);
        break;
      case "chat_start":
        setIsRunning(true);
        break;
      case "chat_done":
        setLogs((prev) => [
          ...prev,
          { agent: "assistant" as AgentName, output: event.output, timestamp: Date.now(), category: "activity" },
        ]);
        break;
      case "error":
        setError(event.output || "Unknown error from server.");
        setLogs((prev) => [
          ...prev,
          { agent: "assistant", output: event.output || "Unknown error from server.", timestamp: Date.now(), category: "error" },
        ]);
        break;
    }
  }

  async function handleGenerate() {
    if (!prompt.trim() || isRunning) return;

    setIsRunning(true);
    setPipeline(INITIAL_PIPELINE);
    setLogs([]);
    setFiles({});
    setMetrics(null);
    setError(null);

    try {
      const response = await fetch(`${API_URL}/run`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session?.token ?? ""}`,
        },
        body: JSON.stringify({ prompt: prompt.trim() }),
      });

      if (!response.ok) {
        if (response.status === 401) clearSession();
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }
      if (!response.body) throw new Error("No response body");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() ?? "";

        for (const part of parts) {
          for (const line of part.split("\n")) {
            if (!line.startsWith("data: ")) continue;
            try {
              const event = JSON.parse(line.slice(6)) as SSEEvent;
              processEvent(event);
            } catch {
              // skip malformed line
            }
          }
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setIsRunning(false);
    }
  }

  if (isAuthLoading) {
    return <div className="auth-loading" role="status">Restoring your session...</div>;
  }

  if (!session) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="workspace-shell min-h-screen text-[var(--ink)]">
      <header className="workbench-header">
        <div className="mx-auto flex w-full max-w-[1680px] items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="brand-mark" aria-hidden="true">M</div>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-white sm:text-base">Multi-Agent Coding Assistant</div>
              <div className="mt-0.5 text-[11px] text-white/65">Developer workspace</div>
            </div>
          </div>
          <div className="account-controls">
            <span className="account-name">{session.user.name}</span>
            <button type="button" className="account-signout" onClick={handleLogout} disabled={isRunning}>
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="page-shell mx-auto flex w-full max-w-[1680px] flex-col gap-5 px-4 py-5 sm:px-6 sm:py-6">
        <section className="workspace-hero" aria-labelledby="workspace-title">
          <div>
            <p className="eyebrow">BUILD WORKSPACE</p>
            <h1 id="workspace-title" className="hero-title mt-1 text-2xl font-semibold leading-tight text-[var(--ink)] sm:text-3xl">What are we creating together?</h1>
          </div>
          <div className="hero-meta">
            <span className="hero-note">crafted with intention</span>
            <p className="hero-subtitle">A thoughtful workflow from first spark to polished product.</p>
          </div>
        </section>

        <section className="composer-panel" aria-labelledby="prompt-label">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label id="prompt-label" htmlFor="project-prompt" className="text-sm font-semibold text-[var(--ink)]">Project brief</label>
            <span className="text-[11px] text-[var(--muted)]">Describe the outcome, users, and constraints</span>
          </div>
          <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-stretch">
            <textarea
              id="project-prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) handleGenerate();
              }}
              placeholder="Build a tool that helps my team plan, track, and ship projects..."
              disabled={isRunning}
              rows={2}
              className="prompt-input min-h-[78px] flex-1 resize-y"
              aria-describedby="prompt-shortcut"
            />
            <button
              onClick={handleGenerate}
              disabled={isRunning || !prompt.trim()}
              className="generate-button min-h-[52px] self-stretch sm:min-w-[166px]"
              aria-label={isRunning ? "Project generation in progress" : "Start project generation"}
            >
              <span>{isRunning ? "WORKING" : "START BUILD"}</span>
              <span aria-hidden="true" className="text-lg">{isRunning ? "···" : "↗"}</span>
            </button>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <span className="mr-1 text-[11px] font-medium text-[var(--muted)]">TRY</span>
            {["A task manager", "A personal portfolio", "A recipe finder"].map((example) => (
              <button
                key={example}
                type="button"
                disabled={isRunning}
                onClick={() => setPrompt(`Build ${example.toLowerCase()} with a polished responsive interface.`)}
                className="prompt-suggestion"
              >
                {example}
              </button>
            ))}
            <span id="prompt-shortcut" className="ml-auto flex items-center gap-1.5 text-[11px] text-[var(--muted)]">
              <kbd>Ctrl</kbd><span aria-hidden="true">+</span><kbd>Enter</kbd><span>to submit</span>
            </span>
          </div>
        </section>

        {error && (
          <div role="alert" className="flex items-start gap-3 rounded-lg border border-[#e8b6aa] bg-[#fff1ed] px-4 py-3 text-sm text-[#8b382a]">
            <span aria-hidden="true">!</span>
            <p className="flex-1">{error}</p>
            <button onClick={() => setError(null)} className="font-semibold underline underline-offset-2">Dismiss</button>
          </div>
        )}

        <div className="workspace-dashboard">
          <aside className="workflow-rail" aria-label="Agent workflow progress">
            <AgentPipeline pipeline={pipeline} />
          </aside>
          <section className="workspace-content" aria-label="Live run workspace">
            <FileExplorer files={files} />
            <div className="workspace-activity">
              <LogPanel logs={logs} isRunning={isRunning} />
              <MetricsPanel metrics={metrics} />
            </div>
          </section>
        </div>
        <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--line)] pt-4 text-[11px] text-[var(--muted)]">
          <span>Built with Gemini and a coordinated agent workflow</span>
          <span>Local workspace · Your generated files stay on this machine</span>
        </footer>
      </main>
    </div>
  );
}
