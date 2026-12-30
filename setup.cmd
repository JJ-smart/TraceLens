@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
py -3.11 -m venv .venv
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Ready. Run start.cmd
pause
exit /b 0
:fail
echo Setup failed. Check Python 3.11 and network access.
pause
exit /b 1
