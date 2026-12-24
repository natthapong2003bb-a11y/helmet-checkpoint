@echo off
setlocal
title Helmet Checkpoint - Start Camera Agent
schtasks.exe /run /tn "HelmetCheckpoint-CameraAgent" >nul 2>&1
if errorlevel 1 (
    echo Camera Agent is not installed yet.
    echo Run INSTALL_CAMERA_AGENT.bat once on the computer connected to the CCTV.
) else (
    echo Camera Agent start request sent.
    echo Check logs\camera-agent.log for the current status.
)
echo.
pause
endlocal
