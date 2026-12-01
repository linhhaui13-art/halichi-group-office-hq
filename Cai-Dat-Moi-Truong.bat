@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI GROUP - Cai Dat Moi Truong Team
powershell -NoProfile -ExecutionPolicy Bypass -File ".\backend\setup_env.ps1"
popd
if /I not "%~1"=="--auto" pause
