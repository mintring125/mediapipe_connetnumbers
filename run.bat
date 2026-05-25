@echo off
REM Nose Number Connect - Run script
REM Double-click to launch the game

title Nose Number Connect

cd /d "%~dp0"

set "PY_EXE=%USERPROFILE%\.pyenv\pyenv-win\versions\3.11.9\python.exe"

if not exist "%PY_EXE%" (
    echo [WARN] pyenv Python 3.11.9 not found.
    echo        Falling back to system Python...
    echo.
    set "PY_EXE=python"
)

echo ============================================
echo   Nose Number Connect
echo ============================================
echo.
echo Python: %PY_EXE%
echo Starting game... please wait.
echo.

"%PY_EXE%" main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Game did not exit cleanly.
    echo         Check dependencies:
    echo         "%PY_EXE%" -m pip install -r requirements.txt
    echo.
    pause
)
