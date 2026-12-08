@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo  Multi-Agent Coding Assistant - Gemini
echo ============================================

if not exist ".env" (
  echo.
  echo ERROR: .env file not found.
  echo Copy .env.example to .env and put your Gemini API key inside.
  echo Example: GEMINI_API_KEY=your_key_here
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  py -m venv .venv 2>nul || python -m venv .venv
)

echo Installing/updating Python dependencies...
call .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo Python dependency installation failed.
  pause
  exit /b 1
)

if not exist "frontend\node_modules" (
  echo Installing frontend dependencies...
  pushd frontend
  call npm install
  if errorlevel 1 (
    popd
    echo Frontend dependency installation failed.
    pause
    exit /b 1
  )
  popd
)

echo.
echo Starting backend and frontend...
start "Multi-Agent Backend" cmd /k "cd /d ""%~dp0"" && .venv\Scripts\python.exe -m uvicorn api:app --reload --port 8000"
start "Multi-Agent Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"

echo.
echo Open http://localhost:5173 in your browser.
echo If the page opens too quickly, wait 5-10 seconds and refresh.
pause
