from state import AgentState
from utils import chat, ANALYSIS_MODEL

SYSTEM = """You are the Analysis Agent for a software project.
Study the user's request and produce a precise requirements analysis.
Identify the goal, user stories, inputs and outputs, constraints, risks, and acceptance criteria.
Focus on what must be true when the project is complete. Use concise headings and bullet points."""


def analysis_node(state: AgentState) -> AgentState:
    print("\n[Analysis Agent] Understanding requirements...")
    analysis = chat(
        SYSTEM,
        state["user_prompt"],
        max_tokens=1400,
        model=ANALYSIS_MODEL,
        _agent="analysis",
    )
    print(f"[Analysis Agent] Analysis:\n{analysis}\n")
    return {**state, "analysis": analysis}
