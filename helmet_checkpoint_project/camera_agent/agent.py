import base64
import os
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import requests
from requests.auth import HTTPDigestAuth
from ultralytics import YOLO


def class_name(value):
    name = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "with_helmet": "helmet",
        "nohelmet": "no_helmet",
        "without_helmet": "no_helmet",
    }
    return aliases.get(name, name)


def open_camera():
    mode = os.getenv("CAMERA_MODE", "dahua_snapshot").strip().lower()
    if mode != "dahua_snapshot":
        source = os.getenv("CAMERA_SOURCE", "0")
        source = int(source) if source.isdigit() else source
        capture = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not capture.isOpened():
            raise SystemExit("เปิดกล้องไม่ได้ ตรวจสอบ CAMERA_SOURCE")
        return ("opencv", capture, None)

    username = os.getenv("CAMERA_USERNAME", "")
    password = os.getenv("CAMERA_PASSWORD", "")
    if not username or not password:
        raise SystemExit("ไม่พบข้อมูลบัญชีกล้องในตัวแปรแวดล้อม")
    session = requests.Session()
    session.auth = HTTPDigestAuth(username, password)
    # Dahua snapshot CGI may close idle keep-alive sockets; use a fresh HTTP connection per snapshot.
    session.headers.update({"User-Agent": "HelmetCheckpoint-CameraAgent/2.2", "Connection": "close"})
    return ("snapshot", session, "http://192.168.1.108/cgi-bin/snapshot.cgi?channel=1")


def read_camera_frame(camera):
    kind, handle, url = camera
    if kind == "opencv":
        ok, frame = handle.read()
        if not ok or frame is None:
            raise RuntimeError("ไม่ได้รับภาพจากกล้อง")
        return frame

    with handle.get(url, timeout=(3, 5), headers={"Connection": "close"}) as response:
        if response.status_code in (401, 403):
            raise RuntimeError(f"กล้องปฏิเสธการยืนยันตัวตนผ่าน HTTP (สถานะ {response.status_code})")
        response.raise_for_status()
        image_bytes = response.content
    frame = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise RuntimeError("กล้องตอบกลับมาแต่ข้อมูลไม่ใช่ภาพ JPEG")
    return frame


def close_camera(camera):
    if camera and camera[0] == "opencv":
        camera[1].release()
    elif camera:
        camera[1].close()


def main():
    server_url = os.getenv("SERVER_URL", "").rstrip("/")
    token = os.getenv("CAMERA_AGENT_TOKEN", "")
    camera_id = os.getenv("CAMERA_ID", "CAM_01")
    model_path = Path(os.getenv(
        "MODEL_PATH",
        Path(__file__).resolve().parents[1] / "helmet_checkpoint" / "data" / "model" / "best.pt",
    )).expanduser().resolve()
    confidence = float(os.getenv("DETECTION_CONFIDENCE", "0.35"))
    cooldown = float(os.getenv("EVENT_COOLDOWN", "10"))
    preview_interval = float(os.getenv("PREVIEW_INTERVAL", "0.15"))
    capture_interval = float(os.getenv("CAMERA_POLL_INTERVAL", "0.16"))

    if not server_url or not token:
        raise SystemExit("กรุณากำหนด SERVER_URL และ CAMERA_AGENT_TOKEN ก่อนเริ่มใช้งาน")
    if not model_path.is_file():
        raise SystemExit(f"ไม่พบโมเดล AI: {model_path}")

    headers = {"Authorization": f"Bearer {token}"}
    model = YOLO(str(model_path))
    camera = open_camera()

    frame_lock = threading.Lock()
    latest = {
        "frame": None,
        "sequence": 0,
        "received_at": 0.0,
        "preview_frame": None,
        "preview_sequence": 0,
    }
    stop_event = threading.Event()
    last_sent = {}
    last_heartbeat = 0.0
    last_processed_sequence = 0

    def capture_loop():
        retry_delay = 0.5
        last_error_log = 0.0
        while not stop_event.is_set():
            try:
                frame = read_camera_frame(camera)
                with frame_lock:
                    latest["frame"] = frame
                    latest["sequence"] += 1
                    latest["received_at"] = time.monotonic()
                retry_delay = 0.5
                # Poll at a sustainable rate instead of overwhelming the camera CGI endpoint.
                stop_event.wait(capture_interval)
            except Exception as exc:
                now_mono = time.monotonic()
                if now_mono - last_error_log >= 5:
                    print(f"Camera capture warning: {type(exc).__name__}: {exc}", flush=True)
                    last_error_log = now_mono
                stop_event.wait(retry_delay)
                retry_delay = min(retry_delay * 2, 3.0)

    def preview_loop():
        last_uploaded_sequence = 0
        last_success_log = 0.0
        while not stop_event.is_set():
            with frame_lock:
                frame = latest["preview_frame"].copy() if latest["preview_frame"] is not None else None
                sequence = latest["preview_sequence"]

            if frame is not None and sequence != last_uploaded_sequence:
                try:
                    height, width = frame.shape[:2]
                    if width > 640:
                        frame = cv2.resize(frame, (640, int(height * 640 / width)), interpolation=cv2.INTER_AREA)
                    ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 55])
                    if ok:
                        response = requests.post(
                            f"{server_url}/api/agent/preview",
                            json={
                                "camera_id": camera_id,
                                "image_base64": base64.b64encode(jpg.tobytes()).decode("ascii"),
                            },
                            headers=headers,
                            timeout=(3, 5),
                        )
                        response.raise_for_status()
                        last_uploaded_sequence = sequence
                        now_mono = time.monotonic()
                        if now_mono - last_success_log >= 15:
                            print(f"Preview uploaded with YOLO annotations: {camera_id}", flush=True)
                            last_success_log = now_mono
                except requests.RequestException as exc:
                    print(f"Preview upload warning: {type(exc).__name__}", flush=True)
                except Exception as exc:
                    print(f"Preview warning: {type(exc).__name__}: {exc}", flush=True)

            stop_event.wait(preview_interval)

    capture_thread = threading.Thread(target=capture_loop, daemon=True, name="camera-capture")
    preview_thread = threading.Thread(target=preview_loop, daemon=True, name="camera-preview")
    capture_thread.start()
    preview_thread.start()
    print(f"Camera Agent started: {camera_id} (mode={camera[0]}, capture_interval={capture_interval}s, preview_interval={preview_interval}s)", flush=True)

    try:
        while not stop_event.is_set():
            with frame_lock:
                frame = latest["frame"].copy() if latest["frame"] is not None else None
                sequence = latest["sequence"]
                received_at = latest["received_at"]

            if frame is None or sequence == last_processed_sequence:
                if received_at and time.monotonic() - received_at > 15:
                    raise RuntimeError("ไม่ได้รับภาพใหม่จากกล้องเกิน 15 วินาที")
                stop_event.wait(0.03)
                continue

            last_processed_sequence = sequence
            now = time.time()

            if now - last_heartbeat >= 5:
                response = requests.post(
                    f"{server_url}/api/agent/heartbeat",
                    json={"camera_id": camera_id, "status": "online"},
                    headers=headers,
                    timeout=(3, 5),
                )
                response.raise_for_status()
                last_heartbeat = now

            result = model.track(frame, persist=True, conf=confidence, verbose=False)[0]

            # Upload the same annotated YOLO frame to the live preview so the
            # browser shows detection boxes and class/confidence labels.
            annotated_frame = result.plot(labels=True, conf=True, line_width=2)
            with frame_lock:
                latest["preview_frame"] = annotated_frame
                latest["preview_sequence"] = sequence

            names = result.names
            for box in result.boxes:
                label = class_name(names[int(box.cls[0])])
                if label not in ("no_helmet", "helmet"):
                    continue

                track_id = int(box.id[0]) if box.id is not None else None
                key = f"{label}:{track_id if track_id is not None else label}"
                if now - last_sent.get(key, 0) < cooldown:
                    continue

                payload = {
                    "camera_id": camera_id,
                    "class_name": label,
                    "confidence": float(box.conf[0]),
                    "track_id": str(track_id) if track_id is not None else "",
                }
                if label == "no_helmet":
                    ok, image = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                    if not ok:
                        continue
                    payload["image_base64"] = base64.b64encode(image.tobytes()).decode("ascii")

                response = requests.post(
                    f"{server_url}/api/agent/events",
                    json=payload,
                    headers=headers,
                    timeout=(3, 12),
                )
                response.raise_for_status()
                last_sent[key] = now
                print(f"ส่งเหตุการณ์ {label} แล้ว (confidence={payload['confidence']:.2f})", flush=True)
    finally:
        stop_event.set()
        capture_thread.join(timeout=4)
        preview_thread.join(timeout=4)
        close_camera(camera)


if __name__ == "__main__":
    main()
