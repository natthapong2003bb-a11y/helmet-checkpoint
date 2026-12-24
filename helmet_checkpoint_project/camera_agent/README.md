# Helmet Checkpoint Camera Agent

Camera Agent runs on a computer that can physically access the camera (for example, the Notebook webcam or a CCTV/NVR on the same LAN). It performs YOLO inference locally and sends helmet-violation events and JPEG evidence to the hosted Flask API. Render cannot directly open a camera connected to your Notebook or private LAN.

## 1. Install

Use Python 3.10 or 3.11, then run:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Configure environment variables

Set these variables on the computer running the camera:

- `SERVER_URL`: the hosted site URL, for example `https://helmet-checkpoint-v2.onrender.com`
- `CAMERA_AGENT_TOKEN`: copy the value of the same key from Render Dashboard > Environment. Do not commit or share it.
- `CAMERA_ID`: `CAM_01`
- `CAMERA_SOURCE`: `0` for the local webcam, or the RTSP URL supplied by the CCTV/NVR administrator.
- `MODEL_PATH`: optional; defaults to the model included at `helmet_checkpoint/data/model/best.pt`.

For PowerShell, set values for the current terminal session:

```powershell
$env:SERVER_URL="https://helmet-checkpoint-v2.onrender.com"
$env:CAMERA_AGENT_TOKEN="paste-token-from-render-environment"
$env:CAMERA_ID="CAM_01"
$env:CAMERA_SOURCE="0"
python agent.py
```

For CCTV, replace `CAMERA_SOURCE` with the RTSP address. Keep the RTSP username and password in the local terminal environment only; never commit them or paste them into chat.

## 3. What it does

- Opens the camera on the Agent computer.
- Runs YOLO locally; the hosted Render service does not need direct access to the camera network.
- Sends a heartbeat every 5 seconds.
- Sends a JPEG evidence image only for `no_helmet` events; the default cooldown is 10 seconds per tracked person (override with `EVENT_COOLDOWN`).
- Event metadata is stored in the hosted app database. `no_helmet` evidence images are uploaded to the connected Google Drive; images are not stored on Render's temporary local filesystem.

The current Agent sends event snapshots, not a continuous live video stream. Live streaming through the website is a separate feature and is not enabled by this integration.


## Quick start for the Dahua CCTV (Windows)

This repository is configured for one camera only: `CAM_01` at `192.168.1.108`.

1. Keep the computer running the agent connected to the same router/LAN as the CCTV.
2. Open the `camera_agent` folder and double-click `START_CAMERA.bat`.
3. Enter the Dahua camera username, camera password, and the value of `CAMERA_AGENT_TOKEN` from Render Dashboard > Environment when prompted. These values are entered locally and must not be sent in chat or committed to GitHub.
4. Press Enter to choose Main Stream (`0`) because that stream was verified in VLC.
5. Keep the terminal window open while the camera is in use. Closing it stops detection.

The launcher checks Python 3.10/3.11, installs the packages into a local virtual environment, and downloads `best.pt` if the model file is missing. It prefers RTSP over TCP for a more stable LAN connection.

After startup, the terminal should show `Camera Agent started: CAM_01`. The website's camera status should change to online after the next heartbeat. The current agent sends detection events and evidence snapshots; it does not stream continuous live video to the website.
