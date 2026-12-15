@echo off
title job-hunter: dashboard
cd /d "%~dp0"
chcp 65001 >nul
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python was not found. Install Python 3.11 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during the install. Then run this file again.
  pause
  exit /b 1
)
rem Drag your job-search folder onto this file. With no folder, it opens the fictional demo.
set "FOLDER=%~1"
if "%FOLDER%"=="" set "FOLDER=%~dp0demo"
%PY% skills\job-hunter\scripts\dashboard_build.py --dir "%FOLDER%" --open
if errorlevel 1 pause
