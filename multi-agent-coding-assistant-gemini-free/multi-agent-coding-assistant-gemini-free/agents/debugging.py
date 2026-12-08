from state import AgentState
from utils import DEVELOPMENT_MODEL, chat


SYSTEM = """You are a debugging specialist. Identify the likely root cause of the review or test failures,
connect each symptom to the relevant generated files, and give a short, ordered repair plan.
Do not claim to have executed code. Be specific and concise."""


def debugging_node(state: AgentState) -> AgentState:
    user_msg = f"""User request:
{state['user_prompt']}

Code review findings:
{state.get('review_feedback', '')}
{state.get('review2_feedback', '')}

Test findings:
{state.get('test_feedback', '')}

Generated files:
{', '.join(state.get('code_files', {}).keys())}"""
    report = chat(SYSTEM, user_msg, max_tokens=900, model=DEVELOPMENT_MODEL, _agent="debugging")
    print(f"[Debugging Agent] Root-cause analysis:\n{report}\n")
    return {**state, "debugging_report": report}