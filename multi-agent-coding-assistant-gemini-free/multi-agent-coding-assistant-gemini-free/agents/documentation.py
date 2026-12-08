from state import AgentState
from utils import PROJECT_MANAGER_MODEL, chat, extract_json


SYSTEM = """You are a technical documentation agent. Return ONLY a JSON object mapping file paths to
complete Markdown file contents. Create README.md, docs/API.md, and docs/USER_GUIDE.md tailored to
the generated project. Document only APIs and features supported by the supplied project details.
Do not include secrets, invented endpoints, placeholders, or commentary outside the JSON."""


def documentation_node(state: AgentState) -> AgentState:
    user_msg = f"""User requirements:
{state['user_prompt']}

Plan:
{state.get('plan', '')}

Architecture:
{state.get('architecture', '')}

Testing result: {state.get('testing_verdict', 'UNKNOWN')}
Known limitations: {state.get('monitoring_feedback', '')}
Generated files: {', '.join(state.get('code_files', {}).keys())}"""
    files = dict(state.get("code_files", {}))
    try:
        raw = chat(SYSTEM, user_msg, max_tokens=6500, model=PROJECT_MANAGER_MODEL, _agent="documentation", json_mode=True)
        files.update(extract_json(raw))
        feedback = f"Created documentation for {len(files)} project file(s)."
    except (RuntimeError, ValueError) as exc:
        feedback = f"Documentation generation did not complete: {exc}"
    print(f"[Documentation Agent] {feedback}\n")
    return {**state, "code_files": files, "documentation_feedback": feedback}