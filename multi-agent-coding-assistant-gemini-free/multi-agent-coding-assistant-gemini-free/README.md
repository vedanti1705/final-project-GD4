# Multi-Agent Coding Assistant — Gemini Free Tier Edition

This is a converted version of the original **Multi-Agent Coding Assistant** . The multi-agent architecture and UI are preserved, but the paid Anthropic/Claude API dependency has been replaced with the **Google Gemini API** so it can be used with a Gemini API free-tier project.

## Lifecycle workflow

```text
Workflow Orchestrator
    → Shared Vector Memory → Requirements Analysis → Project Planning
    → Architecture Design → Code Generation → Code Review → Testing
    → Debugging and repair loop → Documentation → Deployment preparation
    → Monitoring feedback → Project summary → Shared Vector Memory
```

## Models used

| Role | Gemini model |
|---|---|
| Intent classifier | `gemini-3.5-flash-lite` |
| Planner | `gemini-3.5-flash` |
| Architect | `gemini-3.5-flash` |
| Coder | `gemini-3.5-flash` |
| Reviewer 1 | `gemini-3.5-flash-lite` |
| Reviewer 2 | `gemini-3.5-flash-lite` |
| General chat | `gemini-3.5-flash` |

The application still uses **LangGraph + FastAPI + React + TypeScript + Vite + Tailwind CSS + SSE streaming**.

The workflow exposes twelve lifecycle roles in the UI. ChromaDB stores and retrieves related project
decisions locally under `data/agent_memory`. The monitoring role provides post-run health and
instrumentation recommendations; it does not connect to live deployed services. The deployment role
generates Docker and deployment documentation, but cloud publishing still requires a configured
provider account and credentials.

> Note: Gemini's free tier has rate limits. The UI cost column is intentionally shown as `$0.0000` for this free-tier build, but Google can still enforce request/token quotas.

# Quick setup on Windows

## 1. Get a Gemini API key

Create a key in Google AI Studio:

`https://aistudio.google.com/app/apikey`

Do not share the key publicly.

## 2. Create `.env`

In the same folder as `api.py`, copy `.env.example` to a new file named `.env`:

```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

The Python backend now loads `.env` automatically, including when you start Uvicorn directly from PowerShell.

## 3. Easiest Windows start

Double-click:

```text
start_windows.bat
```

The first run creates `.venv`, installs Python dependencies, installs frontend dependencies if necessary, then opens separate backend/frontend terminals.

Open:

`http://localhost:5173`

## 4. Manual Windows start (if needed)

### Backend terminal

```powershell
cd multi-agent-coding-assistant-main
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn api:app --reload --port 8000
```

Check:

`http://localhost:8000/health`

Expected response:

```json
{"status":"ok","missing_keys":[]}
```

### Frontend terminal

```powershell
cd multi-agent-coding-assistant-main\frontend
npm install
npm run dev
```

Then open `http://localhost:5173`.

## SQLite database

The backend automatically creates a local `app.db` SQLite file in the project
root. Completed generated projects are saved with their prompt, generated
files, metrics, and creation time. Passwords are stored as PBKDF2 hashes.
Sign in or create an account when opening the frontend. Successful login and
registration create a 30-day session; session tokens are stored hashed in the
database, while the frontend keeps the active token locally to restore your
session between visits.

Authentication endpoints:

- `POST /auth/register` with `{ "name", "email", "password" }`
- `POST /auth/login` with `{ "email", "password" }`
- `GET /auth/me` to restore the current session
- `POST /auth/logout` to revoke the current session

`POST /run` and `GET /projects` require an `Authorization: Bearer <token>`
header. Project ownership is taken from the authenticated session rather than
from a client-supplied user ID. `/health` remains public for startup checks.

## Example demo prompt

Use a small project for the first demonstration so the free-tier request stays manageable:

```text
Build a simple to-do list web application with add, edit, complete and delete tasks. Use React for the frontend and keep the project small and runnable.
```

You should see the pipeline move through:

`PLAN → ARCH → CODE → REV → END`

Generated files appear in the right-hand file explorer and are also written to `./output/`.

## Important changes from the original project

- Removed `anthropic` Python package.
- Added `google-genai`.
- Added `python-dotenv` so `.env` works directly on Windows.
- Changed environment variable from `ANTHROPIC_API_KEY` to `GEMINI_API_KEY`.
- Replaced Claude model IDs with Gemini 2.5 Flash / Flash-Lite.
- Updated `/health` to check `GEMINI_API_KEY`.
- Updated the UI model labels to Gemini.
- Added `start_windows.bat` and `start_windows.ps1`.

## Original project credit

Original repository: `HamsikaRaj/multi-agent-coding-assistant`

This conversion keeps the original multi-agent project structure and changes the LLM provider/configuration for local demonstration.
