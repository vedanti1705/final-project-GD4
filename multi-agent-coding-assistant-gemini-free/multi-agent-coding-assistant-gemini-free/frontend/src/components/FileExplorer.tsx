import hljs from "highlight.js/lib/core";
import python from "highlight.js/lib/languages/python";
import typescript from "highlight.js/lib/languages/typescript";
import javascript from "highlight.js/lib/languages/javascript";
import json from "highlight.js/lib/languages/json";
import xml from "highlight.js/lib/languages/xml";
import css from "highlight.js/lib/languages/css";
import bash from "highlight.js/lib/languages/bash";
import "highlight.js/styles/atom-one-dark.css";

import JSZip from "jszip";
import { saveAs } from "file-saver";
import { useEffect, useMemo, useState } from "react";

hljs.registerLanguage("python", python);
hljs.registerLanguage("typescript", typescript);
hljs.registerLanguage("javascript", javascript);
hljs.registerLanguage("json", json);
hljs.registerLanguage("html", xml);
hljs.registerLanguage("xml", xml);
hljs.registerLanguage("css", css);
hljs.registerLanguage("bash", bash);

interface Props {
  files: Record<string, string>;
}

const EXT_LANG: Record<string, string> = {
  py: "python",
  ts: "typescript",
  tsx: "typescript",
  js: "javascript",
  jsx: "javascript",
  json: "json",
  html: "html",
  xml: "xml",
  css: "css",
  sh: "bash",
  bash: "bash",
};

function getLang(filename: string): string {
  const ext = filename.split(".").pop()?.toLowerCase() ?? "";
  return EXT_LANG[ext] ?? "plaintext";
}

function basename(path: string): string {
  return path.split("/").pop() ?? path;
}

async function downloadZip(files: Record<string, string>) {
  const zip = new JSZip();
  for (const [path, content] of Object.entries(files)) {
    zip.file(path, content);
  }
  const blob = await zip.generateAsync({ type: "blob" });
  saveAs(blob, "generated-project.zip");
}

export default function FileExplorer({ files }: Props) {
  const filenames = Object.keys(files);
  const [selected, setSelected] = useState<string | null>(null);
  const [copyStatus, setCopyStatus] = useState("");

  // Auto-select first file when files arrive
  useEffect(() => {
    if (filenames.length > 0 && (selected === null || !files[selected])) {
      setSelected(filenames[0]);
    }
  }, [filenames.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps

  const content = selected ? (files[selected] ?? "") : "";
  const lang = selected ? getLang(selected) : "plaintext";

  async function copySelectedFile() {
    if (!content) return;
    try {
      await navigator.clipboard.writeText(content);
      setCopyStatus("File copied to clipboard.");
    } catch {
      setCopyStatus("Clipboard access is unavailable in this browser.");
    }
  }

  const highlighted = useMemo(() => {
    if (!content) return "";
    try {
      return hljs.highlight(content, { language: lang }).value;
    } catch {
      return hljs.highlightAuto(content).value;
    }
  }, [content, lang]);

  return (
    <section className="surface-panel flex min-h-[520px] min-w-0 flex-col overflow-hidden" aria-labelledby="files-title">
      <div className="flex-none border-b border-[var(--line)] px-4 py-3 sm:px-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="eyebrow">PROJECT OUTPUT</p>
            <h2 id="files-title" className="mt-0.5 text-sm font-semibold text-[var(--ink)]">Code workspace</h2>
          </div>
          <div className="flex items-center gap-3">
            {filenames.length > 0 && <span className="hidden text-[11px] text-[var(--body)] sm:inline">{filenames.length} files</span>}
            <button
              type="button"
              onClick={copySelectedFile}
              disabled={!content}
              aria-label={selected ? `Copy ${selected} to clipboard` : "Copy selected file"}
              className="code-action"
            >
              <span aria-hidden="true">▢</span> Copy
            </button>
            {filenames.length > 0 && (
              <button
                type="button"
                onClick={() => downloadZip(files)}
                title="Download all files as a ZIP"
                className="code-action code-action-primary"
              >
                <span aria-hidden="true">↓</span> Download
              </button>
            )}
          </div>
        </div>
        <p className="sr-only" role="status" aria-live="polite">{copyStatus}</p>
      </div>

      {/* File tabs */}
      <div className="flex-none border-b border-[var(--line)] bg-[#111416]">
        <div role="tablist" aria-label="Generated project files" className="flex min-h-[42px] overflow-x-auto">
          {filenames.length === 0 ? (
            <span className="px-4 py-3 text-[11px] text-[var(--body)]">
              Waiting for generated files
            </span>
          ) : (
            filenames.map((f, index) => (
              <button
                key={f}
                id={`file-tab-${index}`}
                onClick={() => setSelected(f)}
                title={f}
                type="button"
                role="tab"
                aria-selected={selected === f}
                aria-controls="generated-code-panel"
                tabIndex={selected === f ? 0 : -1}
                onKeyDown={(event) => {
                  let next = index;
                  if (event.key === "ArrowRight") next = (index + 1) % filenames.length;
                  else if (event.key === "ArrowLeft") next = (index - 1 + filenames.length) % filenames.length;
                  else if (event.key === "Home") next = 0;
                  else if (event.key === "End") next = filenames.length - 1;
                  else return;
                  event.preventDefault();
                  setSelected(filenames[next]);
                  event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>("[role='tab']")[next]?.focus();
                }}
                className={`file-tab whitespace-nowrap border-r border-[var(--line)] px-3 py-2 text-[11px] transition-colors ${
                  selected === f
                    ? "file-tab-selected"
                    : "text-[var(--body)] hover:bg-white/[0.04] hover:text-[var(--ink)]"
                }`}
              >
                {basename(f)}
              </button>
            ))
          )}
        </div>
      </div>

      {/* File path breadcrumb */}
      {selected && (
        <div className="flex-none border-b border-[var(--line)] bg-[#111416] px-4 py-2 font-mono text-[10px] text-[var(--body)]">
          {selected}
        </div>
      )}

      {/* Code view */}
      <div id="generated-code-panel" role="tabpanel" aria-labelledby={selected ? `file-tab-${filenames.indexOf(selected)}` : undefined} aria-label={selected ? `Source for ${selected}` : "Generated source code"} tabIndex={0} className="min-h-0 flex-1 overflow-auto bg-[#101315]">
        {content ? (
          <pre className="m-0 p-4 text-[11px] leading-relaxed sm:p-5">
            <code
              className={`language-${lang} hljs`}
              dangerouslySetInnerHTML={{ __html: highlighted }}
            />
          </pre>
        ) : (
          <div className="grid min-h-[250px] place-items-center p-6 text-center">
            <div>
              <span className="mx-auto mb-3 grid h-11 w-11 place-items-center rounded-lg border border-[var(--line)] bg-[#1b2023] font-mono text-sm font-bold text-[#c3a7ff]" aria-hidden="true">{ "{ }" }</span>
              <p className="text-sm font-medium text-[var(--ink)]">{filenames.length === 0 ? "Generated code appears here." : "Choose a file to inspect."}</p>
              <p className="mt-1 text-xs text-[var(--body)]">Source, documentation, and deployment files</p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
