@echo off
title job-hunter: run all tests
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
echo Running the unit, golden, speed and browser tests...
%PY% -m pytest -p no:cacheprovider
set "TESTS_FAILED=%errorlevel%"
echo.
echo Running the evals...
%PY% skills\job-hunter\evals\run_evals.py
set "EVALS_FAILED=%errorlevel%"
echo.
if "%TESTS_FAILED%%EVALS_FAILED%"=="00" (
  echo ALL GOOD: every test passed and the eval score is above.
) else (
  echo Something failed. Screenshot this window and send it to Claude.
)
pause
