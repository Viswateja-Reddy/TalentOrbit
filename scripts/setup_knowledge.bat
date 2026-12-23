@echo off
setlocal EnableExtensions

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "BACKEND_DIR=%PROJECT_ROOT%\backend"
set "PYTHON_EXE=%BACKEND_DIR%\.venv\Scripts\python.exe"

echo ==================================================
echo TalentOrbit - Knowledge Base Setup (Phase 6.1)
echo ==================================================

if not exist "%PYTHON_EXE%" (
    echo ERROR: Backend virtual environment not found at:
    echo   "%PYTHON_EXE%"
    exit /b 1
)

pushd "%BACKEND_DIR%" || exit /b 1

echo [1/5] Checking Python dependencies...
"%PYTHON_EXE%" -m pip check
if errorlevel 1 (
    popd
    exit /b 1
)

echo [2/5] Checking database migrations...
"%PYTHON_EXE%" -m alembic upgrade head
if errorlevel 1 (
    popd
    exit /b 1
)

echo [3/5] Validating knowledge datasets (dry-run)...
"%PYTHON_EXE%" -m scripts.ingest_knowledge --dry-run
if errorlevel 1 (
    popd
    exit /b 1
)

echo [4/5] Running incremental BGE embedding and Qdrant ingestion...
echo       (Ensure the backend server is stopped before running this step.)
"%PYTHON_EXE%" -m scripts.ingest_knowledge --incremental
if errorlevel 1 (
    popd
    exit /b 1
)

echo [5/5] Verifying SQL-to-Qdrant index consistency...
"%PYTHON_EXE%" -m scripts.ingest_knowledge --verify
if errorlevel 1 (
    popd
    exit /b 1
)

popd
echo.
echo Knowledge base setup completed successfully.
exit /b 0
