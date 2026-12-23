@echo off
setlocal

set "SCRIPT_DIR=%~dp0"

if not exist "%SCRIPT_DIR%start_backend.bat" (
    echo [ERROR] Missing "%SCRIPT_DIR%start_backend.bat".
    exit /b 1
)

if not exist "%SCRIPT_DIR%start_frontend.bat" (
    echo [ERROR] Missing "%SCRIPT_DIR%start_frontend.bat".
    exit /b 1
)

echo Launching TalentOrbit Backend and Frontend in separate terminals...
start "TalentOrbit Backend" /D "%SCRIPT_DIR%" cmd.exe /k call start_backend.bat
start "TalentOrbit Frontend" /D "%SCRIPT_DIR%" cmd.exe /k call start_frontend.bat
echo Both startup windows launched.
