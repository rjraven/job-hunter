@echo off
title job-hunter: install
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
echo Installing the test tools (pytest, Playwright, axe-core)...
echo The skill itself needs nothing but Python.
%PY% -m pip install --upgrade -r requirements-dev.txt
if errorlevel 1 (
  echo.
  echo The install failed. Screenshot this window and send it to Claude.
  pause
  exit /b 1
)
echo.
echo The browser tests use Microsoft Edge or Google Chrome, which you already have.
echo.
echo Done. Next: run-tests.bat
pause
