@echo off
REM ------------------------------------------------------------------
REM  Launch the Smart Civic Streamlit application (Windows).
REM  Creates/activates a virtual environment on first run.
REM ------------------------------------------------------------------
setlocal
cd /d "%~dp0.."

if not exist ".venv" (
    echo Creating virtual environment...
    py -m venv .venv
    call ".venv\Scripts\activate.bat"
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
) else (
    call ".venv\Scripts\activate.bat"
)

python -m streamlit run app.py
endlocal
