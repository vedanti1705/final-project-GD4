from state import AgentState
from utils import chat, extract_json, DEVELOPMENT_MODEL

SYSTEM = """You are the Development Agent.
Fix the generated project using the Testing Agent feedback.
Output ONLY a raw JSON object mapping every affected file path to its complete file contents.
Include unchanged files only when needed for consistency. Never use markdown fences, placeholders,
TODOs, ellipses, or explanations outside the JSON object."""

_FILE_CHAR_LIMIT = 12000


def _format_file(name: str, content: str) -> str:
    suffix = "\n... (truncated; rewrite this file completely)\n" if len(content) > _FILE_CHAR_LIMIT else "\n"
    return f"### {name}\n```\n{content[:_FILE_CHAR_LIMIT]}{suffix}```"


def development_node(state: AgentState) -> AgentState:
    print("\n[Development Agent] Fixing testing issues...")
    file_summary = "\n".join(
        _format_file(name, content)
        for name, content in state.get("code_files", {}).items()
    )
    user_msg = f"""User request:\n{state['user_prompt']}

Design:\n{state['design']}

Debugging report:\n{state.get('debugging_report', '')}

Code review feedback:\n{state.get('review_feedback', '')}\n{state.get('review2_feedback', '')}

Testing feedback:\n{state.get('test_feedback', '')}

Current files:\n{file_summary}

Return the corrected complete file map as JSON."""
    try:
        raw = chat(
            SYSTEM,
            user_msg,
            max_tokens=8192,
            model=DEVELOPMENT_MODEL,
            _agent="development",
            json_mode=True,
        )
        code_files = extract_json(raw)
    except (RuntimeError, ValueError) as exc:
        print(f"[Development Agent] Warning: repair failed - {exc}")
        code_files = state.get("code_files", {})
    return {**state, "code_files": code_files, "development_notes": state.get("test_feedback", "")}
