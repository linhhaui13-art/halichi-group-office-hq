@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - BAT NAO AI THUE BAO TREN MAY CHU

echo ================================================================
echo   HALICHI GROUP - KICH HOAT BO NAO AI ANTIGRAVITY (0D PHI LE)
echo ================================================================
echo.

set "AGYEXE="
if exist "%USERPROFILE%\.gemini\bin\agy.exe" set "AGYEXE=%USERPROFILE%\.gemini\bin\agy.exe"
if "%AGYEXE%"=="" if exist "%LOCALAPPDATA%\agy\bin\agy.exe" set "AGYEXE=%LOCALAPPDATA%\agy\bin\agy.exe"
if "%AGYEXE%"=="" if exist "%USERPROFILE%\.local\bin\agy.exe" set "AGYEXE=%USERPROFILE%\.local\bin\agy.exe"

if "%AGYEXE%"=="" (
    echo [Buoc 1/3] Dang tai va cai dat bo chay ngam chinh chu cua Antigravity...
    echo (Vui long doi khoang 15-40 giay tuy toc do mang)
    echo.
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://antigravity.google/cli/install.ps1 | iex"
    if exist "%LOCALAPPDATA%\agy\bin\agy.exe" set "AGYEXE=%LOCALAPPDATA%\agy\bin\agy.exe"
    if "%AGYEXE%"=="" if exist "%USERPROFILE%\.gemini\bin\agy.exe" set "AGYEXE=%USERPROFILE%\.gemini\bin\agy.exe"
    if "%AGYEXE%"=="" if exist "%USERPROFILE%\.local\bin\agy.exe" set "AGYEXE=%USERPROFILE%\.local\bin\agy.exe"
) else (
    echo [Buoc 1/3] Da thay bo chay ngam Antigravity san tren may:
    echo   %AGYEXE%
)

if "%AGYEXE%"=="" (
    echo.
    echo [LOI] Chua cai duoc bo chay ngam Antigravity. Hay kiem tra ket noi mang roi thu lai.
    popd
    pause
    exit /b 1
)

echo.
echo [Buoc 2/3] Dang kiem tra dang nhap tai khoan Antigravity...
"%AGYEXE%" models >nul 2>nul
if errorlevel 1 (
    echo.
    echo Trinh duyet se tu mo de anh dang nhap tai khoan Google Antigravity.
    echo Sau khi dang nhap thanh cong tren trinh duyet, quay lai cua so nay cho chay tiep...
    "%AGYEXE%" -p "tra loi dung 1 tu: OK"
)

echo.
echo Danh sach mo hinh AI da nhan dien duoc:
"%AGYEXE%" models

echo.
echo [Buoc 3/3] Dang lam moi May Chu Trung Tam de ca 15 nhan su AI nhan nao moi...
powershell -NoProfile -Command "$c = Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue; if ($c) { foreach ($p in ($c | Select-Object -ExpandProperty OwningProcess -Unique)) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }; Start-Sleep -Milliseconds 1200 }"
call ".\Chay-May-Chu-Trung-Tam.bat" --background
timeout /t 3 /nobreak >nul

echo.
echo Kiem tra trang thai bo nao AI tren May Chu:
powershell -NoProfile -Command "try { $r = Invoke-RestMethod 'http://localhost:8787/api/ai-engine/status' -TimeoutSec 8; if ($r.agyAvailable) { Write-Host '  [THANH CONG] 15 nhan su AI da ket noi nao that:' $r.agyPath -ForegroundColor Green } else { Write-Host '  [CHUA NHAN] May Chu chua thay bo nao AI.' -ForegroundColor Yellow } } catch { Write-Host '  May Chu dang khoi dong, doi 5 giay roi bam F5 tren trinh duyet.' -ForegroundColor Yellow }"

echo.
echo ================================================================
echo   HOAN TAT! Anh co the dong cua so nay va bam F5 tren trinh duyet.
echo ================================================================
popd
pause
