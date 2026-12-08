from state import AgentState
from utils import chat, extract_json, CODER_MODEL

SYSTEM = """You are an expert software engineer. Output ONLY a raw JSON object — no explanation, no markdown, no code fences.

The JSON must look exactly like this:
{"path/to/file.py": "full file content here", "path/to/other.py": "full file content here"}

Rules:
- Start your response with { and end with }
- Every file in the architecture must be a key in the JSON
- Values are complete file contents — no placeholders, no TODOs, no ellipses
- Escape newlines as \\n and double quotes as \\" inside values
- No text before or after the JSON object"""

_ARCH_CHAR_LIMIT = 4000


def coder_node(state: AgentState) -> AgentState:
    retry = state.get("retry_count", 0)
    feedback = "\n".join(
        value for value in (
            state.get("review_feedback", ""),
            state.get("review2_feedback", ""),
            state.get("test_feedback", ""),
            state.get("debugging_report", ""),
        ) if value
    )
    print(f"\n[Code Agent] Generating code (attempt {retry + 1})...")

    design = state["design"]
    if len(design) > _ARCH_CHAR_LIMIT:
        design = design[:_ARCH_CHAR_LIMIT] + "\n... (truncated for brevity)"

    user_msg = f"""User request:\n{state['user_prompt']}

Requirements analysis:\n{state['analysis']}

Project plan:\n{state.get('plan', '')}

Architecture:\n{state.get('architecture', '')}

Design (summary):\n{design}"""

    if feedback:
        user_msg += f"""

IMPORTANT - You are fixing a previous attempt that FAILED testing.
You MUST address every issue listed below. Do not skip any point.
Rewrite the affected files completely with all issues resolved.

Testing issues to fix:
{feedback}"""

    raw = chat(
        SYSTEM,
        user_msg,
        max_tokens=16384,
        model=CODER_MODEL,
        _agent="code",
        json_mode=True,
    )

    try:
        code_files = extract_json(raw)
    except ValueError as e:
        print(f"[Coder] Warning: could not parse JSON response — {e}")
        code_files = state.get("code_files", {})

    print(f"[Code Agent] Generated {len(code_files)} file(s): {list(code_files.keys())}")
    return {**state, "code_files": code_files}
