@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "ROOT=%~dp0.."

rem Preferir Python del venv Windows del proyecto
if exist "%ROOT%\venv\Scripts\python.exe" (
  set "PY=%ROOT%\venv\Scripts\python.exe"
  goto :run
)

rem Launcher py (Python instalado en Windows)
where py >nul 2>&1
if not errorlevel 1 (
  set "PY=py -3"
  goto :run
)

where python >nul 2>&1
if not errorlevel 1 (
  set "PY=python"
  goto :run
)

echo ERROR: No se encontro Python. Instala Python 3 o crea venv en %ROOT%
pause
exit /b 127

:run
echo [OSINT Users] %PY% run_osint_users.py %*
%PY% run_osint_users.py %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
exit /b %RC%
