@echo off
setlocal
title EconMemory C20-UAX
set "PYTHONUTF8=1"
set "RAIZ=%~dp0"
cd /d "%RAIZ%"
if not exist ".econmemory-local\data\economics.sqlite" (
  echo Falta restaurar el snapshot privado. Consulta las instrucciones del README.
  pause
  exit /b 1
)
if not exist ".econmemory-local\data\chunks.jsonl" (
  echo Falta el corpus documental privado.
  pause
  exit /b 1
)
cd /d "%RAIZ%.econmemory-local"
if exist "%RAIZ%.venv\Scripts\python.exe" (
  "%RAIZ%.venv\Scripts\python.exe" uax.py
) else (
  py -3 uax.py
)
if errorlevel 1 pause
