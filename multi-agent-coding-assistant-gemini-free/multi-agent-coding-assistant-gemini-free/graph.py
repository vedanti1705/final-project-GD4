from langgraph.graph import StateGraph, END

from state import AgentState
from agents.analysis import analysis_node
from agents.architect import architect_node
from agents.design import design_node
from agents.coder import coder_node
from agents.testing import MAX_TEST_ATTEMPTS, testing_node, route_after_testing
from agents.development import development_node
from agents.project_manager import project_manager_node
from agents.planner import planner_node
from agents.reviewer import reviewer_node
from agents.reviewer2 import reviewer2_node
from agents.debugging import debugging_node
from agents.documentation import documentation_node
from agents.deployment import deployment_node
from agents.monitoring import monitoring_node


def route_after_review(state: AgentState) -> str:
    if state.get("verdict", "FAIL") == "PASS":
        return "reviewer2"
    return "documentation" if state.get("retry_count", 0) >= MAX_TEST_ATTEMPTS else "debugging"


def route_after_security_review(state: AgentState) -> str:
    if state.get("verdict2", "FAIL") == "PASS":
        return "testing"
    return "documentation" if state.get("retry_count", 0) >= MAX_TEST_ATTEMPTS else "debugging"


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("analysis", analysis_node)
    graph.add_node("planner", planner_node)
    graph.add_node("architect", architect_node)
    graph.add_node("design", design_node)
    graph.add_node("coder", coder_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("reviewer2", reviewer2_node)
    graph.add_node("testing", testing_node)
    graph.add_node("debugging", debugging_node)
    graph.add_node("development", development_node)
    graph.add_node("documentation", documentation_node)
    graph.add_node("deployment", deployment_node)
    graph.add_node("monitoring", monitoring_node)
    graph.add_node("project_manager", project_manager_node)

    graph.set_entry_point("analysis")
    graph.add_edge("analysis", "planner")
    graph.add_edge("planner", "architect")
    graph.add_edge("architect", "design")
    graph.add_edge("design", "coder")
    graph.add_edge("coder", "reviewer")
    graph.add_conditional_edges(
        "reviewer",
        route_after_review,
        {"reviewer2": "reviewer2", "debugging": "debugging", "documentation": "documentation"},
    )
    graph.add_conditional_edges(
        "reviewer2",
        route_after_security_review,
        {"testing": "testing", "debugging": "debugging", "documentation": "documentation"},
    )
    graph.add_conditional_edges(
        "testing",
        route_after_testing,
        {"debugging": "debugging", "documentation": "documentation"},
    )
    graph.add_edge("debugging", "development")
    graph.add_edge("development", "coder")
    graph.add_edge("documentation", "deployment")
    graph.add_edge("deployment", "monitoring")
    graph.add_edge("monitoring", "project_manager")
    graph.add_edge("project_manager", END)

    return graph.compile()
