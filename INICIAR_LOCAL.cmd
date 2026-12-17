@echo off
setlocal
title EconMemory C20-UAX
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist "data\economics.sqlite" (
  echo Falta el snapshot privado. Consulta el README y restaura el paquete del autor.
  pause
  exit /b 1
)
if not exist "data\chunks.jsonl" (
  echo Falta el corpus documental privado.
  pause
  exit /b 1
)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" local_launcher.py
) else (
  py -3 local_launcher.py
)
if errorlevel 1 pause
