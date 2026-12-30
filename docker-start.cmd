@echo off
cd /d "%~dp0"
if not defined TRACELENS_PORT set "TRACELENS_PORT=18086"
docker compose up --build -d --wait
if errorlevel 1 (
  echo Start failed. Check Docker Desktop and run docker compose logs.
  pause
  exit /b 1
)
echo http://127.0.0.1:%TRACELENS_PORT%/runs#shipping
pause
