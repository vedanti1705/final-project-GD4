import asyncio
import json
import os
import re
import threading
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import time as _time
from database import (
    authenticate_user,
    create_session,
    create_user,
    get_session_user,
    list_projects,
    revoke_session,
    save_project,
)
from agents.testing import MAX_TEST_ATTEMPTS
from graph import build_graph
from state import AgentState
from utils import (
    chat,
    write_output_files,
    start_metrics_collection,
    get_collected_metrics,
    CLASSIFIER_MODEL,
    CHAT_MODEL,
)

CLASSIFY_SYSTEM = """You classify user intent. Reply with exactly one word: 'generate' or 'chat'.
- 'generate': user wants to build, create, code, or make a software project/app/script/tool
- 'chat': anything else — questions, explanations, general conversation"""

CHAT_SYSTEM = """You are a helpful AI assistant. Answer clearly and concisely.
You are embedded in a multi-agent coding tool, so coding and technical questions are common,
but answer any topic the user asks about."""


def _classify(prompt: str) -> str:
    result = chat(CLASSIFY_SYSTEM, prompt, max_tokens=64, model=CLASSIFIER_MODEL)
    return "generate" if "generate" in result.lower() else "chat"

app = FastAPI(title="Multi-Agent Coding Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuthRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(AuthRequest):
    name: str


class ProjectRequest(BaseModel):
    prompt: str


def _require_session(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=401,
            detail="Sign in to continue",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization[7:].strip()
    user = get_session_user(token) if token else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Session is invalid or expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"token": token, "user": user}


def _create_authenticated_session(user: dict[str, str]) -> dict[str, Any]:
    token, expires_at = create_session(user["id"])
    return {"user": user, "token": token, "expires_at": expires_at}


@app.post("/auth/register")
def register(req: RegisterRequest) -> dict:
    if (
        not req.name.strip()
        or len(req.name.strip()) > 100
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", req.email.strip())
        or len(req.password) < 8
    ):
        raise HTTPException(
            status_code=400,
            detail="Enter a valid email, a name, and a password with at least 8 characters",
        )
    try:
        user = create_user(req.name, req.email, req.password)
        return _create_authenticated_session(user)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(status_code=409, detail="Email is already registered") from exc
        raise


@app.post("/auth/login")
def login(req: AuthRequest) -> dict:
    user = authenticate_user(req.email, req.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return _create_authenticated_session(user)


@app.get("/projects")
def projects(session: dict[str, Any] = Depends(_require_session)) -> dict:
    return {"projects": list_projects(session["user"]["id"])}


@app.get("/auth/me")
def current_user(session: dict[str, Any] = Depends(_require_session)) -> dict:
    return {"user": session["user"]}


@app.post("/auth/logout")
def logout(session: dict[str, Any] = Depends(_require_session)) -> dict[str, bool]:
    revoke_session(session["token"])
    return {"ok": True}


@app.get("/health")
def health() -> dict:
    missing = []
    if not os.environ.get("GEMINI_API_KEY"):
        missing.append("GEMINI_API_KEY")
    return {"status": "ok", "missing_keys": missing}


class RunRequest(ProjectRequest):
    pass


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload)}\n\n"


_DISPLAY_AGENT: dict[str, str] = {
    "analysis": "analysis",
    "planner": "planner",
    "architect": "architect",
    "design": "architect",
    "coder": "coder",
    "reviewer": "reviewer",
    "reviewer2": "reviewer",
    "testing": "testing",
    "debugging": "debugging",
    "development": "debugging",
    "documentation": "documentation",
    "deployment": "deployment",
    "monitoring": "monitoring",
    "project_manager": "project_manager",
}


def _next_agent(node: str, update: dict[str, Any]) -> str | None:
    if node == "reviewer":
        if update.get("verdict", "FAIL") == "PASS":
            return "reviewer"
        return "documentation" if update.get("retry_count", 0) >= MAX_TEST_ATTEMPTS else "debugging"
    if node == "reviewer2":
        if update.get("verdict2", "FAIL") == "PASS":
            return "testing"
        return "documentation" if update.get("retry_count", 0) >= MAX_TEST_ATTEMPTS else "debugging"
    if node == "testing":
        if update.get("testing_verdict", "FAIL") == "PASS":
            return "documentation"
        return "documentation" if update.get("retry_count", 0) >= MAX_TEST_ATTEMPTS else "debugging"
    next_agents = {
        "analysis": "planner",
        "planner": "architect",
        "architect": "architect",
        "design": "coder",
        "coder": "reviewer",
        "debugging": "debugging",
        "development": "coder",
        "documentation": "deployment",
        "deployment": "monitoring",
    }
    return next_agents.get(node)


def _get_output(node: str, update: dict[str, Any]) -> str:
    if node == "analysis":
        return update.get("analysis", "")
    if node == "planner":
        return update.get("plan", "")
    if node == "architect":
        return update.get("architecture", "")
    if node == "design":
        return update.get("design", "")
    if node == "coder":
        files: dict[str, str] = update.get("code_files", {})
        return f"Generated {len(files)} file(s): {list(files.keys())}"
    if node == "reviewer":
        return f"Verdict: {update.get('verdict', '?')} - {update.get('review_feedback', '')}"
    if node == "reviewer2":
        return f"Security verdict: {update.get('verdict2', '?')} - {update.get('review2_feedback', '')}"
    if node == "testing":
        verdict = update.get("testing_verdict", "?")
        feedback = update.get("test_feedback", "")
        return f"Verdict: {verdict} - {feedback}"
    if node == "development":
        return f"Applied fixes: {update.get('development_notes', '')}"
    if node == "debugging":
        return update.get("debugging_report", "")
    if node == "documentation":
        return update.get("documentation_feedback", "")
    if node == "deployment":
        return update.get("deployment_feedback", "")
    if node == "monitoring":
        return update.get("monitoring_feedback", "")
    if node == "project_manager":
        return update.get("project_status", "")
    return ""


@app.post("/run")
async def run_pipeline(
    req: RunRequest,
    session: dict[str, Any] = Depends(_require_session),
) -> StreamingResponse:
    q: asyncio.Queue[str | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def emit(payload: dict[str, Any]) -> None:
        loop.call_soon_threadsafe(q.put_nowait, _sse(payload))

    def run_in_thread() -> None:
        try:
            start_metrics_collection()
            run_start = _time.time()

            intent = _classify(req.prompt)

            if intent == "chat":
                emit({"type": "chat_start", "agent": "assistant", "output": "", "files": {}})
                response = chat(CHAT_SYSTEM, req.prompt, max_tokens=1024, model=CHAT_MODEL, _agent="assistant")
                emit({"type": "chat_done", "agent": "assistant", "output": response, "files": {}})
                return

            initial_state: AgentState = {
                "user_prompt": req.prompt,
                "plan": "",
                "architecture": "",
                "analysis": "",
                "design": "",
                "code_files": {},
                "test_feedback": "",
                "review_feedback": "",
                "review2_feedback": "",
                "verdict": "",
                "verdict2": "",
                "development_notes": "",
                "debugging_report": "",
                "documentation_feedback": "",
                "deployment_feedback": "",
                "monitoring_feedback": "",
                "retry_count": 0,
                "testing_verdict": "",
                "project_status": "",
            }

            graph = build_graph()
            final_code_files: dict[str, str] = {}
            final_state: dict = {}

            for event in graph.stream(
                initial_state,
                stream_mode="updates",
                config={"recursion_limit": 100},
            ):
                for node_name, update in event.items():
                    if node_name == "__end__":
                        continue

                    output = _get_output(node_name, update)

                    if "code_files" in update:
                        final_code_files = update["code_files"]
                    final_state.update(update)

                    display_agent = _DISPLAY_AGENT[node_name]
                    emit({"type": "agent_done", "agent": display_agent, "output": output, "files": {}})
                    next_agent = _next_agent(node_name, update)
                    if next_agent:
                        emit({"type": "agent_start", "agent": next_agent, "output": "", "files": {}})

            emit({"type": "files", "agent": "", "output": "", "files": final_code_files})
            write_output_files(final_code_files)

            # Emit metrics
            agent_metrics = get_collected_metrics()
            total_elapsed = _time.time() - run_start
            total_in  = sum(v["input_tokens"]  for v in agent_metrics.values())
            total_out = sum(v["output_tokens"] for v in agent_metrics.values())
            total_cost = sum(v["cost"] for v in agent_metrics.values())
            review_passed = final_state.get("testing_verdict", "FAIL") == "PASS"
            metrics = {
                "agents": agent_metrics,
                "total_input_tokens": total_in,
                "total_output_tokens": total_out,
                "total_cost": round(total_cost, 6),
                "total_elapsed": round(total_elapsed, 2),
                "review_passed": review_passed,
            }
            project_id = save_project(
                req.prompt,
                final_code_files,
                metrics,
                session["user"]["id"],
            )
            emit({
                "type": "metrics",
                "agent": "",
                "output": "",
                "files": {},
                "metrics": {**metrics, "project_id": project_id},
            })

        except Exception as exc:
            emit({"type": "error", "agent": "", "output": str(exc), "files": {}})
        finally:
            loop.call_soon_threadsafe(q.put_nowait, None)

    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()

    async def event_stream() -> AsyncGenerator[str, None]:
        while True:
            item = await q.get()
            if item is None:
                break
            yield item

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
