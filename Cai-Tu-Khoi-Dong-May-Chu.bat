@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - Cai Dat May Chu Chay Ngam 24/7

echo ================================================================
echo   CAI DAT CHE DO MAY CHU BAT TU 24/7 TREN PC DE BAN
echo ================================================================
echo 1. Tat che do tu ngu dong (Sleep/Hibernate) khi cam dien AC...
powercfg /change standby-timeout-ac 0 >nul 2>nul
powercfg /change hibernate-timeout-ac 0 >nul 2>nul
powercfg /change monitor-timeout-ac 30 >nul 2>nul

echo 2. Dang ky tu dong khoi dong May Chu ngay khi bat Windows...
set "BAT_PATH=%~dp0Chay-May-Chu-Trung-Tam.bat"
schtasks /Create /F /TN "HALICHI_MasterServer_24x7" /SC ONLOGON /TR "\"%BAT_PATH%\" --background" >nul 2>nul
if errorlevel 1 (
    echo [Luu y] Khong du quyen schtasks, dang tao Shortcut trong thu muc Startup cua Windows...
    powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Startup') + '\HALICHI_MasterServer_24x7.lnk'); $s.TargetPath = '%BAT_PATH%'; $s.Arguments = '--background'; $s.WorkingDirectory = '%~dp0'; $s.Save()"
)

echo 3. Mo cong 8787 cho mang noi bo & Tailscale tren Windows Firewall...
netsh advfirewall firewall add rule name="HALICHI Office HQ 8787" dir=in action=allow protocol=TCP localport=8787 >nul 2>nul

echo.
echo [Hoan tat] Tu nay he bat may tinh de ban len la May Chu Trung Tam tu chay ngam 24/7!
echo Dang khoi dong May Chu ngay bay gio...
call "%BAT_PATH%" --background
timeout /t 2 /nobreak >nul
start "" "http://localhost:8787"
popd
pause
