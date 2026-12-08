from state import AgentState
from utils import chat, TESTING_MODEL

MAX_TEST_ATTEMPTS = 5

SYSTEM = """You are the Testing Agent for a code generation tool.
Inspect the requested behavior, design, and generated files as if you were testing the project.
Look for missing requirements, syntax errors, broken imports, incomplete core logic, and
integration problems. Be practical and specific.

Respond in exactly this format:
VERDICT: PASS
FEEDBACK: one sentence explaining why the project is ready

or:
VERDICT: FAIL
FEEDBACK: specific files and fixes required"""


def testing_node(state: AgentState) -> AgentState:
    print("\n[Testing Agent] Checking generated project...")
    file_summary = "\n".join(
        f"### {name}\n```\n{content[:3500]}{'...' if len(content) > 3500 else ''}\n```"
        for name, content in state.get("code_files", {}).items()
    )
    user_msg = f"""Requirements analysis:\n{state['analysis']}

Design:\n{state['design']}

Generated files:\n{file_summary}"""
    raw = chat(SYSTEM, user_msg, max_tokens=1300, model=TESTING_MODEL, _agent="testing")
    print(f"[Testing Agent] Response:\n{raw}\n")
    verdict = "PASS" if "VERDICT: PASS" in raw.upper() else "FAIL"
    feedback = raw.strip()
    for line in raw.splitlines():
        if line.upper().startswith("FEEDBACK:"):
            feedback = line.split(":", 1)[1].strip()
            break
    return {
        **state,
        "testing_verdict": verdict,
        "test_feedback": feedback,
        "retry_count": state.get("retry_count", 0) + (0 if verdict == "PASS" else 1),
    }


def route_after_testing(state: AgentState) -> str:
    if state.get("testing_verdict", "FAIL") == "PASS" or state.get("retry_count", 0) >= MAX_TEST_ATTEMPTS:
        return "documentation"
    return "debugging"
