@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.cmd first.
  pause
  exit /b 1
)
echo TraceLens http://127.0.0.1:18084/runs#semantic
".venv\Scripts\python.exe" -B api.py
pause
