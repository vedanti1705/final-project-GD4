from state import AgentState
from utils import ARCHITECT_MODEL, chat, extract_json


SYSTEM = """You are a deployment preparation agent. Return ONLY a JSON object mapping file paths to
complete file contents. Generate practical Docker and local deployment assets that fit the supplied
architecture, such as Dockerfile, docker-compose.yml, and docs/DEPLOYMENT.md. Never include real
credentials, assume cloud credentials exist, or claim to deploy anything. Keep cloud publishing
steps documented and gated on the user's own credentials."""


def deployment_node(state: AgentState) -> AgentState:
    user_msg = f"""User request:
{state['user_prompt']}

Architecture:
{state.get('architecture', '')}

Existing project files:
{', '.join(state.get('code_files', {}).keys())}

Prepare runnable local container assets and concise instructions. Do not overwrite application source."""
    files = dict(state.get("code_files", {}))
    try:
        raw = chat(SYSTEM, user_msg, max_tokens=5000, model=ARCHITECT_MODEL, _agent="deployment", json_mode=True)
        files.update(extract_json(raw))
        feedback = "Deployment artifacts prepared; cloud deployment still requires user credentials and a target platform."
    except (RuntimeError, ValueError) as exc:
        feedback = f"Deployment artifact generation did not complete: {exc}"
    print(f"[Deployment Agent] {feedback}\n")
    return {**state, "code_files": files, "deployment_feedback": feedback}