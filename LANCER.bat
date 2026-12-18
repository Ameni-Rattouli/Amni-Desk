@echo off
setlocal
cd /d "%~dp0"
title Amni Desk

where py >nul 2>nul
if %errorlevel%==0 (set PY=py -3) else (set PY=python)

if not exist ".venv\Scripts\python.exe" (
  echo Creation de l'environnement Python...
  %PY% -m venv .venv || goto :error
)

if not exist ".venv\.deps_ok" (
  echo Installation des dependances ^(premiere fois : quelques minutes^)...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip || goto :error
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
  echo ok> ".venv\.deps_ok"
)

".venv\Scripts\python.exe" main.py
if errorlevel 1 goto :error
exit /b 0

:error
echo.
echo Une erreur est survenue.
echo Verifiez que Python 3.11 a 3.13 est installe ^(python.org^),
echo en cochant "Add python.exe to PATH" pendant l'installation.
pause
exit /b 1
