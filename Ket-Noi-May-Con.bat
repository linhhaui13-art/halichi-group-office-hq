@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - Ket Noi May Con Vao May Chu Trung Tam

set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if "%PYEXE%"=="" set "PYEXE=python"

echo ================================================================
echo   HALICHI GROUP - KET NOI MAY CON VAO MAY CHU TRUNG TAM
echo ================================================================
echo.
set /p "SERVER_IP=1. Nhap dia chi Tailscale hoac IP LAN cua May Chu (vd 100.88.12.34): "
set /p "ROLE_PIN=2. Nhap Ma PIN 6 so duoc cap rieng cho May Con cua ban: "
echo.
echo Dang kiem tra duong truyen va xac thuc vai tro...

"%PYEXE%" ".\backend\hq_remote_cli.py" connect --url "%SERVER_IP%" --pin "%ROLE_PIN%"
if errorlevel 1 (
    echo.
    echo [Loi] Khong ket noi duoc toi May Chu hoac sai Ma PIN!
    echo Hay kiem tra Tailscale da bat tren ca 2 may chua va thu lai.
    popd
    pause
    exit /b 1
)

for /f "usebackq delims=" %%U in (`powershell -NoProfile -Command "$c = Get-Content -Raw -Encoding UTF8 'config.client.json' | ConvertFrom-Json; Write-Output ($c.remoteServerUrl + '/?pin=' + $c.rolePin)"`) do set "OPEN_URL=%%U"

echo.
echo [Thanh cong] Da luu cau hinh May Con cho Antigravity va Trinh duyet Web!
if not "%OPEN_URL%"=="" start "" "%OPEN_URL%"
popd
pause
