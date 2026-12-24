@echo off
setlocal
cd /d "%~dp0"
title Helmet Checkpoint - Dahua Camera Agent
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_dahua_agent.ps1"
if errorlevel 1 (
    echo.
    echo Camera Agent stopped because of an error.
) else (
    echo.
    echo Camera Agent has stopped.
)
echo.
pause
endlocal
