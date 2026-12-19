@echo off
setlocal
title Lumynth Voice Setup
cd /d "%~dp0"
where python >nul 2>&1 || (echo Install Python 3.12 first. It is only used for the control panel. & pause & exit /b 1)
echo Lumynth Voice 0.4.1 - Native Rust engine setup
echo Downloads verified native voice components and one Persian-ready multilingual model.
python -m src.native_engine setup --language fa --model whisper_large_v3_turbo
if errorlevel 1 (
  echo Setup failed. Read the error above and retry.
  pause
  exit /b 1
)
python -m src.native_ui
if errorlevel 1 pause
