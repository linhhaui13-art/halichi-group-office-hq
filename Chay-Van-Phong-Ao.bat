@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - Van Phong Ao HQ v4.0 (0.0.0.0:8787)
set "HALICHI_ALLOW_EXTERNAL_WRITE=1"

set "PYEXE="
if exist "config.local.json" (
    for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "$c = Get-Content -Raw -Encoding UTF8 'config.local.json' | ConvertFrom-Json; if ($c.pythonExe -and (Test-Path $c.pythonExe)) { Write-Output $c.pythonExe }"`) do set "PYEXE=%%I"
)
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if "%PYEXE%"=="" set "PYEXE=python"

if /I "%~1"=="--legacy-ps1" (
    powershell -NoProfile -ExecutionPolicy Bypass -File ".\backend\server.ps1" -Port 8787
    popd
    exit /b 0
)

"%PYEXE%" -c "import aiohttp" >nul 2>nul
if errorlevel 1 (
    echo [Canh bao] Chua cai thu vien aiohttp. Dang tu dong chay Cai-Dat-Moi-Truong.bat ...
    call ".\Cai-Dat-Moi-Truong.bat" --auto
)

echo Dang khoi dong HALICHI GROUP - May Chu Trung Tam 24/7 (0.0.0.0:8787) ...
if /I "%~1"=="--auto" (
    start "HALICHI Master Server 24x7" /min "%PYEXE%" ".\backend\server_watchdog.py" --host 0.0.0.0 --port 8787
    powershell -NoProfile -Command "Start-Sleep -Milliseconds 1400"
    start "" "http://localhost:8787"
    popd
    exit /b 0
)
start "" powershell -NoProfile -Command "Start-Sleep -Milliseconds 1400; Start-Process 'http://localhost:8787'"
"%PYEXE%" ".\backend\server_watchdog.py" --host 0.0.0.0 --port 8787
popd
pause
