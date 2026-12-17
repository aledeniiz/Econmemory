@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3.12 -V >nul 2>nul
if not errorlevel 1 (
  py -3.12 iniciar_studio.py
  goto end
)
py -3.11 -V >nul 2>nul
if not errorlevel 1 (
  py -3.11 iniciar_studio.py
  goto end
)
:python
python iniciar_studio.py
:end
pause
