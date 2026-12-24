@echo off
setlocal
title Helmet Checkpoint - Stop Camera Agent
schtasks.exe /end /tn "HelmetCheckpoint-CameraAgent"
if errorlevel 1 (
    echo Could not stop the task. It may not be installed or running.
)
echo.
pause
endlocal
