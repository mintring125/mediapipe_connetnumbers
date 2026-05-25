@echo off
chcp 65001 >nul
title 코로 잇는 수의 순서 (웹 버전 실행기)

cd /d "%~dp0"
cd web

echo ============================================
echo   코로 잇는 수의 순서 - 로컬 웹 서버 실행
echo ============================================
echo.
echo http://localhost:8000 주소로 서버를 시작합니다.
echo.

start http://localhost:8000

where python >nul 2>nul
if not errorlevel 1 goto run_system_python
set "PY_EXE=%USERPROFILE%\.pyenv\pyenv-win\versions\3.11.9\python.exe"
goto run_server

:run_system_python
set "PY_EXE=python"

:run_server
"%PY_EXE%" -m http.server 8000
