from state import AgentState
from utils import TESTING_MODEL, chat


SYSTEM = """You are a monitoring and feedback agent for a generated software project.
Review the available test and code-review outcomes. Summarize current health, known risks, and
three practical metrics or log signals the project should monitor after deployment. Do not claim
to have access to a running deployment or live telemetry."""


def monitoring_node(state: AgentState) -> AgentState:
    user_msg = f"""Project request: {state['user_prompt']}
Test verdict: {state.get('testing_verdict', 'UNKNOWN')}
Test feedback: {state.get('test_feedback', '')}
Code review: {state.get('review_feedback', '')}
Security review: {state.get('review2_feedback', '')}
Deployment preparation: {state.get('deployment_feedback', '')}
Files: {', '.join(state.get('code_files', {}).keys())}"""
    feedback = chat(SYSTEM, user_msg, max_tokens=1000, model=TESTING_MODEL, _agent="monitoring")
    print(f"[Monitoring Agent] Post-run feedback:\n{feedback}\n")
    return {**state, "monitoring_feedback": feedback}