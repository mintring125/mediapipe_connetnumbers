@echo off
REM Diagnostic - prints environment info to console

title Diagnostic - Nose Number Connect

cd /d "%~dp0"

set "PY_EXE=%USERPROFILE%\.pyenv\pyenv-win\versions\3.11.9\python.exe"

if not exist "%PY_EXE%" (
    set "PY_EXE=python"
)

"%PY_EXE%" diag.py
echo.
pause
