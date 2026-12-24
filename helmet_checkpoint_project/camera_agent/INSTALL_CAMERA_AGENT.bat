@echo off
setlocal
cd /d "%~dp0"
title Helmet Checkpoint - One-time Camera Setup
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_camera_agent.ps1"
if errorlevel 1 (
    echo.
    echo Camera Agent setup failed. Check the error above.
) else (
    echo.
    echo Camera Agent setup finished.
)
echo.
pause
endlocal
