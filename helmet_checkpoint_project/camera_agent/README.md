# Helmet Checkpoint Camera Agent

The Camera Agent is installed on **one always-on Windows computer** that can access the Dahua CCTV on the same local network. It runs the YOLO model locally and sends camera status, detection metadata, and violation evidence to the hosted website.

**Other computers do not install Python, do not install the Camera Agent, and do not enter camera credentials.** They only open the website in a browser.

Render cannot directly open the CCTV's private LAN address. The local Camera Agent is the secure bridge between the camera network and the hosted app. Do not expose RTSP port 554 to the public internet.

## One-time setup (Windows)

Use the full repository ZIP or clone the repository so that both `camera_agent` and the `helmet_checkpoint` model folder are present.

1. Choose one Windows computer that stays powered on and is connected to the same router/LAN as the camera.
2. Install Python 3.10 or 3.11 on that computer.
3. Open `camera_agent` and double-click `FIX_AND_INSTALL_CAMERA_AGENT.bat`. This copies the agent into `C:\\HCAM\\camera_agent` first, keeping the Python environment path short to avoid Windows long-path installation errors.\n4. Complete the setup prompts in the new `C:\\HCAM\\camera_agent` location.
5. The installer creates a local Python virtual environment, installs dependencies, checks/downloads `best.pt`, and asks once for the Dahua username/password and Render `CAMERA_AGENT_TOKEN`.
6. The password and token are saved as Windows DPAPI-protected SecureString values in `.camera-agent-secrets.xml`. They can be decrypted only by the same Windows user on the same computer. Do not upload or share this file.
7. The installer registers a Windows Task Scheduler task and starts the agent immediately. The task starts again automatically whenever that Windows user signs in and is configured to retry after failures.

Keep the selected computer powered on, signed in, connected to the camera LAN, and prevent it from sleeping. The agent runs hidden in the background. Its log is at `C:\\HCAM\\camera_agent\\logs\\camera-agent.log`.

## Daily controls

- No daily action is required after successful setup.
- `C:\\HCAM\\camera_agent\\START_CAMERA.bat`: request the registered background task to start.
- `STOP_CAMERA.bat`: stop the running task.
- To remove the task, run PowerShell as the same Windows user and execute:
  `Unregister-ScheduledTask -TaskName "HelmetCheckpoint-CameraAgent" -Confirm:$false`
- To change camera credentials or the Render token, run `INSTALL_CAMERA_AGENT.bat` again.

Do not delete the `camera_agent` folder, its `.venv`, or the local credential file while the Agent is in use.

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
