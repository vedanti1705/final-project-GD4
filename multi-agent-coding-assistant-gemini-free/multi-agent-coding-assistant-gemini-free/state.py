from typing import TypedDict


class AgentState(TypedDict):
    user_prompt: str
    plan: str
    architecture: str
    analysis: str
    design: str
    code_files: dict
    test_feedback: str
    review_feedback: str
    review2_feedback: str
    verdict: str
    verdict2: str
    development_notes: str
    debugging_report: str
    documentation_feedback: str
    deployment_feedback: str
    monitoring_feedback: str
    retry_count: int
    testing_verdict: str   # "PASS" | "FAIL"
    project_status: str
