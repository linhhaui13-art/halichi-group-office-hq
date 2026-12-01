@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - Van Phong Ao HQ
echo Dang khoi dong HALICHI GROUP - Van Phong Ao tai http://localhost:8787 ...
start "" "http://localhost:8787"
if /I "%~1"=="--auto" (
    start "HALICHI GROUP - Van Phong Ao HQ" powershell -NoProfile -ExecutionPolicy Bypass -File ".\backend\server.ps1" -Port 8787
    popd
    exit /b 0
)
powershell -NoProfile -ExecutionPolicy Bypass -File ".\backend\server.ps1" -Port 8787
popd
pause
