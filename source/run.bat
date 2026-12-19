@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo Follow the setup steps in README.md first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" "game\main.py"
if errorlevel 1 (
    pause
    exit /b 1
)
