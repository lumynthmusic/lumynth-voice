@echo off
cd /d "%~dp0"
python -m src.native_ui
if errorlevel 1 pause
