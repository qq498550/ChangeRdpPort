@echo off
chcp 65001 >nul
echo ==========================================
echo   ChangeRdpPort - PyInstaller Build
echo ==========================================
echo.

REM Check if PyInstaller is installed
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Installing PyInstaller...
    pip install pyinstaller
    echo.
)

echo [*] Building...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name "ChangeRdpPort" ^
    --add-data "ChangeRdpPort.py;." ^
    --hidden-import tkinter ^
    --hidden-import winreg ^
    --hidden-import ctypes ^
    --uac-admin ^
    --clean ^
    ChangeRdpPort.py

echo.
if %errorlevel% equ 0 (
    echo ==========================================
    echo   Build succeeded!
    echo   Output: dist\ChangeRdpPort.exe
    echo ==========================================
) else (
    echo ==========================================
    echo   Build failed. Check errors above.
    echo ==========================================
)

pause
