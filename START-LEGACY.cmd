@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run INSTALL-LEGACY.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m src.ui
