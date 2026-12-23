@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "FRONTEND_DIR=%PROJECT_ROOT%\frontend"

if not exist "%FRONTEND_DIR%\package.json" (
    echo [ERROR] Frontend package.json not found at "%FRONTEND_DIR%\package.json".
    exit /b 1
)

if not exist "%FRONTEND_DIR%\node_modules" (
    echo [ERROR] Frontend dependencies are not installed in "%FRONTEND_DIR%\node_modules".
    echo Run "npm install" inside "%FRONTEND_DIR%" first.
    exit /b 1
)

where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm.cmd was not found in PATH. Install Node.js first.
    exit /b 1
)

cd /d "%FRONTEND_DIR%"
echo Starting TalentOrbit Frontend on http://localhost:5173 ...
call npm.cmd run dev
