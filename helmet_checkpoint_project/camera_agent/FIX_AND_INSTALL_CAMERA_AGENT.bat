@echo off
setlocal
title Helmet Checkpoint - Fix Long Path and Install

set "SOURCE=%~dp0"
set "TARGET=C:\HCAM\camera_agent"

echo.
echo Helmet Checkpoint - Short Path Installer
echo This copies the Camera Agent to C:\HCAM to avoid Windows long-path issues.
echo.

if not exist "%SOURCE%install_camera_agent.ps1" (
  echo ERROR: install_camera_agent.ps1 was not found.
  echo Please run this file from the extracted camera_agent folder.
  pause
  exit /b 1
)

if not exist "C:\HCAM" mkdir "C:\HCAM"
if not exist "%TARGET%" mkdir "%TARGET%"

echo Copying Camera Agent files to C:\HCAM...
robocopy "%SOURCE%" "%TARGET%" /E /R:2 /W:2 /XD ".venv" "logs" /XF ".camera-agent-secrets.xml"
if errorlevel 8 (
  echo ERROR: Could not copy the Camera Agent files.
  pause
  exit /b 1
)

echo.
echo Starting the installer from the short path...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "C:\HCAM\camera_agent\install_camera_agent.ps1"
if errorlevel 1 (
  echo.
  echo Installation failed. Please send a screenshot of the error.
  pause
  exit /b 1
)

echo.
echo Setup finished. The working files are in C:\HCAM\camera_agent
pause
endlocal
