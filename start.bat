@echo off
title Prompt-to-3D Launcher
echo ============================================
echo   Prompt-to-3D - Starting Backend + Frontend
echo ============================================
echo.

if not exist "%~dp0PT3-backend\venv\Scripts\activate.bat" (
  echo The backend is not installed yet. Follow "Quick start" in README.md first.
  pause
  exit /b 1
)
if not exist "%~dp0PT3-frontend\node_modules" (
  echo The frontend is not installed yet. Run "npm ci" in PT3-frontend first.
  pause
  exit /b 1
)

rem -- Backend ------------------------------------------------------------------
echo [1/2] Starting Backend (FastAPI on http://127.0.0.1:8000) ...
start "PT3 Backend" cmd /k "cd /d %~dp0PT3-backend && call venv\Scripts\activate && python run.py"

rem Give the server a moment to boot before the browser opens
timeout /t 3 /nobreak >nul

rem -- Frontend -----------------------------------------------------------------
echo [2/2] Starting Frontend (Vite on http://localhost:5173) ...
start "PT3 Frontend" cmd /k "cd /d %~dp0PT3-frontend && npm run dev"

echo.
echo Both servers are starting in separate windows.
echo   Backend  -> http://127.0.0.1:8000
echo   Frontend -> http://localhost:5173
echo.
echo Close those windows (or press Ctrl+C inside them) to stop.
pause
