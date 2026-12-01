@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - Van Phong Ao HQ v2.0

set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if "%PYEXE%"=="" set "PYEXE=python"

if /I "%~1"=="--legacy-ps1" (
    powershell -NoProfile -ExecutionPolicy Bypass -File ".\backend\server.ps1" -Port 8787
    popd
    exit /b 0
)

echo Dang khoi dong HALICHI GROUP - Van Phong Ao v2.0 (SQLite WAL + FTS5 + AGY CLI) tai http://localhost:8787 ...
start "" "http://localhost:8787"
if /I "%~1"=="--auto" (
    start "HALICHI GROUP - Van Phong Ao HQ v2.0" "%PYEXE%" ".\backend\app.py" --port 8787
    popd
    exit /b 0
)
"%PYEXE%" ".\backend\app.py" --port 8787
popd
pause
