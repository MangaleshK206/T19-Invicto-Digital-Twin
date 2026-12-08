@echo off
setlocal
cd /d "%~dp0"
echo === T19 Offline Windows executable build ===
echo Builds must be executed on Windows to produce a Windows .exe.
where py >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Install Python 3.11 or 3.12 first.
    pause
    exit /b 1
)
py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onedir --name "T19_Invicto_Digital_Twin" ^
    --collect-all streamlit --collect-all plotly ^
    --hidden-import pandas --hidden-import xlsxwriter --hidden-import openpyxl ^
    --add-data "app.py;." ^
    --add-data "models;models" ^
    --add-data "ui;ui" ^
    --add-data "data;data" ^
    --add-data "static;static" ^
    --add-data ".streamlit;.streamlit" ^
    run_app.py
if %ERRORLEVEL% NEQ 0 (
    echo Build failed. See packaging guidance in docs\WINDOWS_PACKAGING.md.
    pause
    exit /b 1
)
echo Executable folder: dist\T19_Invicto_Digital_Twin\
echo Keep the entire onedir folder together for offline use.
pause
