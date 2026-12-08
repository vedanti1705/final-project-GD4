from state import AgentState
from utils import chat, PROJECT_MANAGER_MODEL

SYSTEM = """You are the Project Manager Agent.
Review the completed software-generation run and summarize delivery status.
Confirm whether the requirements were addressed, mention the testing result, and identify any
remaining limitation. Be concise and use this format:
STATUS: COMPLETE or STATUS: NEEDS_ATTENTION
SUMMARY: one or two sentences"""


def project_manager_node(state: AgentState) -> AgentState:
    print("\n[Project Manager Agent] Finalizing project status...")
    user_msg = f"""User request:\n{state['user_prompt']}

Requirements analysis:\n{state['analysis']}

Testing verdict:\n{state.get('testing_verdict', 'UNKNOWN')}

Testing feedback:\n{state.get('test_feedback', '')}

Code review:\n{state.get('review_feedback', '')}
{state.get('review2_feedback', '')}

Deployment preparation:\n{state.get('deployment_feedback', '')}

Monitoring feedback:\n{state.get('monitoring_feedback', '')}

Files generated: {', '.join(state.get('code_files', {}).keys())}"""
    status = chat(
        SYSTEM,
        user_msg,
        max_tokens=700,
        model=PROJECT_MANAGER_MODEL,
        _agent="project_manager",
    )
    print(f"[Project Manager Agent] Status:\n{status}\n")
    return {**state, "project_status": status}
