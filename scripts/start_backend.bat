@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "BACKEND_DIR=%PROJECT_ROOT%\backend"
set "VENV_PYTHON=%BACKEND_DIR%\.venv\Scripts\python.exe"

if not exist "%BACKEND_DIR%\main.py" (
    echo [ERROR] Backend entrypoint not found at "%BACKEND_DIR%\main.py".
    exit /b 1
)

if not exist "%VENV_PYTHON%" (
    echo [ERROR] Backend virtual environment not found at "%VENV_PYTHON%".
    echo Create it inside "%BACKEND_DIR%" and install requirements.txt first.
    exit /b 1
)

cd /d "%BACKEND_DIR%"
echo Starting TalentOrbit Backend on http://127.0.0.1:8000 ...
"%VENV_PYTHON%" -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
