# Helmet Checkpoint Camera Agent

The Camera Agent runs on **one Windows middle computer** that is connected to the same local network as the Dahua CCTV whenever live camera detection is needed. This can be a borrowed computer for a classroom demo; it does not need to be permanently installed at the camera location. During use, keep it powered on and connected while the Agent sends the camera preview and detection events to the hosted website.

**Other computers only open the website in a browser.** They do not need Python, Camera Agent installation, or camera credentials.

Render cannot directly open the CCTV's private LAN address. The local Camera Agent is the secure bridge between the camera network and the hosted app. Do not expose RTSP port 554 to the public internet.

## One-time setup (Windows)

1. Choose a Windows computer that can connect to the same router/LAN as the camera and is available during the live demo.
2. Install Python 3.10 or 3.11 on that computer.
3. Download the single [latest installer](https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/camera_agent/FIX_AND_INSTALL_CAMERA_AGENT.bat).
4. Double-click the downloaded `FIX_AND_INSTALL_CAMERA_AGENT.bat`. It downloads the current Agent scripts into `C:\\HCAM\\camera_agent` before starting setup, so old files in a ZIP folder cannot overwrite the latest fix.
5. Complete the Dahua username/password and Render `CAMERA_AGENT_TOKEN` prompts. Use RTSP subtype `0` for Main Stream.
6. The installer creates a short-path Python virtual environment, downloads the project's `best.pt` model, installs dependencies, and saves the encrypted credentials in the current Windows user's `%LOCALAPPDATA%\\HelmetCheckpoint\\camera-agent-secrets.xml`. The values are protected using Windows DPAPI; do not upload or share the file.
7. The installer registers a Windows Task Scheduler task and starts the Agent immediately. The task starts again when that same Windows user signs in and is configured to retry after failures.

Keep the selected computer powered on, signed in, connected to the camera LAN, and prevent it from sleeping. The agent runs hidden in the background. Its log is at `C:\\HCAM\\camera_agent\\logs\\camera-agent.log`.

## Daily controls

- No daily action is required after successful setup.
- `C:\\HCAM\\camera_agent\\START_CAMERA.bat`: request the registered background task to start.
- `STOP_CAMERA.bat`: stop the running task.
- To remove the task, run PowerShell as the same Windows user and execute:
  `Unregister-ScheduledTask -TaskName "HelmetCheckpoint-CameraAgent" -Confirm:$false`
- To update the Agent, download and run the [latest installer](https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/camera_agent/FIX_AND_INSTALL_CAMERA_AGENT.bat) again.
- To change camera credentials or the Render token, run the latest installer again.

Do not delete `C:\\HCAM\\camera_agent`, its `.venv`, or the local credential file while the Agent is in use.

## Current camera configuration

- Camera ID: `CAM_01`
- Camera: Dahua DH-IPC-DHW4431EPM-ASE
- Camera LAN address: `192.168.1.108`
- RTSP port: `554`
- RTSP stream: Main Stream (`subtype=0`)
- Cooldown: 10 seconds per tracked person

## What it does

- Sends a heartbeat to the hosted app every 5 seconds.
- Sends detection events to the hosted app.
- Uploads an evidence snapshot only when `no_helmet` is detected; helmet-wearing events do not attach evidence images.
- The Agent sends a resized, annotated JPEG preview about once per second to the authenticated website preview endpoint. The website displays this as a near-live preview while the Agent is connected; it is not a full-frame-rate continuous video stream. Detection still runs locally on the Camera Agent computer.
