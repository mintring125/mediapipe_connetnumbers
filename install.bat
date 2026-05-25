@echo off
REM Nose Number Connect - Dependency install script
REM Run this once before the first launch

title Install - Nose Number Connect

cd /d "%~dp0"

set "PY_EXE=%USERPROFILE%\.pyenv\pyenv-win\versions\3.11.9\python.exe"

if not exist "%PY_EXE%" (
    echo [WARN] pyenv Python 3.11.9 not found.
    echo        Falling back to system Python...
    echo.
    set "PY_EXE=python"
)

echo ============================================
echo   Installing required libraries
echo ============================================
echo.
echo Python: %PY_EXE%
echo.

"%PY_EXE%" -m pip install --upgrade pip
if errorlevel 1 goto :error

"%PY_EXE%" -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo ============================================
echo   Done! You can now run run.bat
echo ============================================
pause
exit /b 0

:error
echo.
echo [ERROR] Installation failed.
echo         Check your internet connection and Python install.
pause
exit /b 1
