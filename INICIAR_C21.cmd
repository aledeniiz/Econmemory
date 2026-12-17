@echo off
setlocal
title EconMemory C21 - experimental
set "PYTHONUTF8=1"
set "RAIZ=%~dp0"
cd /d "%RAIZ%"
if not exist ".econmemory-local\data\economics.sqlite" (
  echo Falta restaurar el snapshot privado C20. Consulta el README.
  pause
  exit /b 1
)
if not exist ".econmemory-local\data\chunks.jsonl" (
  echo Falta el corpus documental privado.
  pause
  exit /b 1
)
xcopy /E /I /Y "experimental\c21" ".econmemory-local\c21" >nul
if errorlevel 1 (
  echo No se pudo copiar la variante C21.
  pause
  exit /b 1
)
cd /d "%RAIZ%.econmemory-local"
if exist "%RAIZ%.venv\Scripts\python.exe" (
  "%RAIZ%.venv\Scripts\python.exe" -m c21.server
) else (
  py -3 -m c21.server
)
if errorlevel 1 pause
