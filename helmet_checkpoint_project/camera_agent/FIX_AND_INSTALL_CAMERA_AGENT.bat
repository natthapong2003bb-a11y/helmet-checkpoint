@echo off
setlocal EnableExtensions
title Helmet Checkpoint - Camera Agent Installer

set "TARGET=C:\HCAM\camera_agent"
set "BASE=https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/camera_agent/"

echo.
echo Helmet Checkpoint - Latest Camera Agent Installer
echo Updating the installer files from the project repository...
echo.

if not exist "C:\HCAM" mkdir "C:\HCAM"
if not exist "%TARGET%" mkdir "%TARGET%"

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $target='C:\HCAM\camera_agent'; $base='https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/camera_agent/'; $files=@('agent.py','requirements.txt','install_camera_agent.ps1','run_dahua_agent.ps1'); foreach($file in $files){ Invoke-WebRequest -Uri ($base+$file) -OutFile (Join-Path $target $file) -UseBasicParsing -TimeoutSec 180 }"
if errorlevel 1 (
  echo ERROR: Could not update Camera Agent files from GitHub.
  echo Check the Internet connection and run this file again.
  pause
  exit /b 1
)

echo.
echo Starting the updated installer...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%TARGET%\install_camera_agent.ps1"
if errorlevel 1 (
  echo.
  echo Installation failed. Please capture the latest error message.
  pause
  exit /b 1
)

echo.
echo Setup finished. Camera Agent files are in %TARGET%
pause
endlocal
