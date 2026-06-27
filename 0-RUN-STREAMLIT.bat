@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "ROOT=%~dp0.."

if exist "%ROOT%\venv\Scripts\python.exe" (
  echo [OSINT Users Streamlit] venv\Scripts\python.exe -m streamlit ...
  "%ROOT%\venv\Scripts\python.exe" -m streamlit run streamlit_app.py
  goto :done
)

where py >nul 2>&1
if not errorlevel 1 (
  echo [OSINT Users Streamlit] py -m streamlit ...
  py -3 -m streamlit run streamlit_app.py
  goto :done
)

where python >nul 2>&1
if not errorlevel 1 (
  python -m streamlit run streamlit_app.py
  goto :done
)

echo ERROR: No se encontro Python / Streamlit.
pause
exit /b 127

:done
if errorlevel 1 pause
