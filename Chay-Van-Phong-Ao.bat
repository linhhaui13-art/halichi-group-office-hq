@echo off
chcp 65001 >nul
title HALICHI GROUP - Van Phong Ao HQ
echo Dang khoi dong HALICHI GROUP - Van Phong Ao tai http://localhost:8787 ...
start "" "http://localhost:8787"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0server.ps1" -Port 8787
pause
