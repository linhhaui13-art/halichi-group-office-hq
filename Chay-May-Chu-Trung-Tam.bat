@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - MAY CHU TRUNG TAM 24/7 (Port 8787)
set "HALICHI_ALLOW_EXTERNAL_WRITE=1"

set "PYEXE="
if exist "config.local.json" (
    for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "$c = Get-Content -Raw -Encoding UTF8 'config.local.json' | ConvertFrom-Json; if ($c.pythonExe -and (Test-Path $c.pythonExe)) { Write-Output $c.pythonExe }"`) do set "PYEXE=%%I"
)
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if "%PYEXE%"=="" set "PYEXE=python"

"%PYEXE%" -c "import aiohttp" >nul 2>nul
if errorlevel 1 (
    echo [Canh bao] Chua cai thu vien aiohttp. Dang tu dong chay Cai-Dat-Moi-Truong.bat ...
    call ".\Cai-Dat-Moi-Truong.bat" --auto
)

echo ================================================================
echo   HALICHI GROUP - MAY CHU TRUNG TAM 24/7 (4 GHE CHI HUY + AI)
echo ================================================================
"%PYEXE%" -c "import sys; sys.path.insert(0, 'backend'); from core.auth_roles import RoleAuthManager; r = RoleAuthManager('.').get_public_summary(include_pins=True, include_cto_pin=True, port=8787); print('  Dia chi Tailscale :', ', '.join(r['tailscaleUrls']) or '(Hay bat Tailscale tren may nay)'); print('  Dia chi Wi-Fi LAN :', ', '.join(r['lanUrls']) or 'http://localhost:8787'); print('  PIN Ghe 3 CTO Vu  :', r['ctoPin']); print('  PIN Ghe 2 CEO Linh:', r['ceoPin']); print('  PIN Ghe 4 SX Tuan :', r['producerPin']); print('  PIN Kiem Duyet QA :', r['qaPin'])"
echo ================================================================

powershell -NoProfile -Command "Start-Process -FilePath '%PYEXE%' -ArgumentList '.\backend\server_watchdog.py --host 0.0.0.0 --port 8787 --detached' -WorkingDirectory '%~dp0' -WindowStyle Hidden"

if /I "%~1"=="--background" (
    popd
    exit /b 0
)

timeout /t 2 /nobreak >nul
start "" "http://localhost:8787"
echo.
echo [THANH CONG] May Chu Trung Tam da chay ngam bat tu 24/7!
echo Ban CO THE DONG (X) bang den nay ma May Chu van tiep tuc quay phim va phuc vu 4 may!
echo.
popd
pause
