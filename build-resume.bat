@echo off
title job-hunter: resume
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
rem Drag your profile.md onto this file. With no file, it uses the fictional demo profile.
set "PROFILE=%~1"
if "%PROFILE%"=="" set "PROFILE=%~dp0demo\profile.md"
for %%F in ("%PROFILE%") do set "OUT=%%~dpFresume.pdf"
%PY% skills\job-hunter\scripts\resume_build.py --profile "%PROFILE%" --out "%OUT%"
echo.
echo Done. The resume is next to the profile: %OUT%
pause
