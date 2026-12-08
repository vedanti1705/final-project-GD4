from state import AgentState
from utils import chat, DESIGN_MODEL

SYSTEM = """You are the Design Agent for a software project.
Turn the requirements analysis into an implementation-ready design.
Specify the technology choices, directory tree, responsibilities, interfaces, data models,
UI behavior, and important error-handling paths. Be concrete because a Code Agent will
use your output directly. Do not write the implementation itself."""


def design_node(state: AgentState) -> AgentState:
    print("\n[Design Agent] Creating implementation design...")
    user_msg = f"""User request:\n{state['user_prompt']}

Requirements analysis:\n{state['analysis']}

Create the complete implementation design."""
    design = chat(SYSTEM, user_msg, max_tokens=1800, model=DESIGN_MODEL, _agent="design")
    print(f"[Design Agent] Design:\n{design}\n")
    return {**state, "design": design}
