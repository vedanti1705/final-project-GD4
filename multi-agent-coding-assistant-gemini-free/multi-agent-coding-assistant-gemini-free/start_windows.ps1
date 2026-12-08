$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "============================================"
Write-Host " Multi-Agent Coding Assistant - Gemini"
Write-Host "============================================"

if (-not (Test-Path ".env")) {
    Write-Host "ERROR: .env file not found." -ForegroundColor Red
    Write-Host "Copy .env.example to .env and put your Gemini API key inside."
    Write-Host "Example: GEMINI_API_KEY=your_key_here"
    exit 1
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment..."
    try { py -m venv .venv } catch { python -m venv .venv }
}

Write-Host "Installing/updating Python dependencies..."
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt

if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "Installing frontend dependencies..."
    Push-Location frontend
    npm install
    Pop-Location
}

$root = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; & '.\.venv\Scripts\python.exe' -m uvicorn api:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm run dev"

Write-Host ""
Write-Host "Open http://localhost:5173 in your browser." -ForegroundColor Cyan
Write-Host "If the page opens too quickly, wait 5-10 seconds and refresh."
