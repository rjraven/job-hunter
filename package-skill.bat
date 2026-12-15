@echo off
title job-hunter: package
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
%PY% tools\package_skill.py
if errorlevel 1 (
  echo The package test failed. Screenshot this window and send it to Claude.
) else (
  echo.
  echo Done. The packages are in the dist folder.
)
pause
