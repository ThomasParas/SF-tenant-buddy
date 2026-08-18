@echo off
REM Windows: double-click this file to start SF Tenant Buddy.
cd /d "%~dp0"
set PYTHONUNBUFFERED=1
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m app.launch
) else (
  echo Missing .venv — see README install steps.
  python -m app.launch
)
if errorlevel 1 pause
