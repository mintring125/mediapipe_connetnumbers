@echo off
REM Nose Number Connect - Web Runner
title Nose Number Connect (Web)

cd /d "%~dp0"

if not exist "web" (
    echo [ERROR] web directory not found.
    pause
    exit /b
)

cd web

set "PY_EXE=%USERPROFILE%\.pyenv\pyenv-win\versions\3.11.9\python.exe"

if not exist "%PY_EXE%" (
    set "PY_EXE=python"
)

echo ============================================
echo   Nose Number Connect - Web Local Server
echo ============================================
echo.
echo Starting Python web server on http://localhost:8000...
echo.

REM Open the default browser to the local server
start http://localhost:8000

REM Run the python server from the web directory
"%PY_EXE%" -m http.server 8000

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start Python web server.
    echo         Please make sure Python is installed and added to PATH.
    echo.
    pause
)
