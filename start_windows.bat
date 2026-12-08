@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv || goto failed
  ) else (
    py -3 -m venv .venv || goto failed
  )
)

set "APP_PYTHON=.venv\Scripts\python.exe"
"%APP_PYTHON%" -c "import streamlit as st, numpy as np, pandas, plotly, xlsxwriter, openpyxl; assert hasattr(st.components, 'v2') and hasattr(np, 'trapezoid')" >nul 2>&1
if errorlevel 1 (
  echo Installing the app's Python dependencies for this folder...
  "%APP_PYTHON%" -m pip install -r requirements.txt || goto failed
)

"%APP_PYTHON%" run_app.py || goto failed
exit /b 0

:failed
echo The dashboard could not start. See README.md for Python installation and setup.
pause
exit /b 1
