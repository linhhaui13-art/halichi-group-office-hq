@echo off
pushd "%~dp0"
chcp 65001 >nul
title HALICHI STUDIO - TAO BIEU TUONG TREN MAN HINH MAY TINH

echo ================================================================
echo   HALICHI STUDIO - TAO BIEU TUONG KET NOI TREN DESKTOP
echo ================================================================
echo.

set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if "%PYEXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if "%PYEXE%"=="" set "PYEXE=python"

"%PYEXE%" ".\backend\create_desktop_shortcut.py"
if errorlevel 1 (
    echo [LOI] Chua tao duoc bieu tuong. Vui long thu lai.
    popd
    pause
    exit /b 1
)

echo.
echo [THANH CONG] Da dat bieu tuong "HALICHI STUDIO" len man hinh Desktop va Start Menu!
echo.
echo Meo hay: Anh co the bam chuot phai vao bieu tuong HALICHI STUDIO
echo          roi chon "Pin to taskbar" de ghim co dinh duoi thanh cong cu giong Zalo!
echo.
popd
if /I not "%~1"=="--auto" pause
