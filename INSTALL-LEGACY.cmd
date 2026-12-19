@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1 || (echo Install Python 3.12 first. & pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv || (pause & exit /b 1)
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || (pause & exit /b 1)
echo Downloading Persian-ready multilingual quality model. Internet is needed only for the download.
".venv\Scripts\python.exe" -m src.main --language fa --model large-v3 --download-model || (pause & exit /b 1)
".venv\Scripts\python.exe" -m src.ui
