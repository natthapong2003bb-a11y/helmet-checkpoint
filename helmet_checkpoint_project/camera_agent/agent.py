import base64
import os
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
    if mode == "dahua_snapshot":
        # Dahua HTTP snapshot endpoint with Digest Authentication.
        # This avoids RTSP URL parsing and special-character credential issues.
        username = os.getenv("CAMERA_USERNAME", "")
        password = os.getenv("CAMERA_PASSWORD", "")
        if not username or not password:
            raise SystemExit("ไม่พบข้อมูลบัญชีกล้องในตัวแปรแวดล้อม")
        session = requests.Session()
        session.auth = HTTPDigestAuth(username, password)
        session.headers.update({"User-Agent": "HelmetCheckpoint-CameraAgent/2.0"})
        return ("snapshot", session, "http://192.168.1.108/cgi-bin/snapshot.cgi?channel=1")

    source = os.getenv("CAMERA_SOURCE", "0")
    source = int(source) if source.isdigit() else source
    capture = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not capture.isOpened():
        raise SystemExit("เปิดกล้องไม่ได้ ตรวจสอบ CAMERA_SOURCE")
    return ("opencv", capture, None)


def read_camera_frame(camera):
    kind, handle, url = camera
    if kind == "opencv":
        ok, frame = handle.read()
        return frame if ok else None

    response = handle.get(url, timeout=(3, 5))
    if response.status_code in (401, 403):
        raise RuntimeError(f"กล้องปฏิเสธการยืนยันตัวตนผ่าน HTTP (สถานะ {response.status_code})")
    response.raise_for_status()
    frame_bytes = np.frombuffer(response.content, dtype=np.uint8)
    frame = cv2.imdecode(frame_bytes, cv2.IMREAD_COLOR)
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

    if not server_url or not token:
        raise SystemExit("กรุณากำหนด SERVER_URL และ CAMERA_AGENT_TOKEN ก่อนเริ่มใช้งาน")
    if not model_path.is_file():
        raise SystemExit(f"ไม่พบโมเดล AI: {model_path}")

    headers = {"Authorization": f"Bearer {token}"}
    model = YOLO(str(model_path))
    camera = open_camera()

    last_sent = {}
    last_heartbeat = 0
    last_preview = 0
    print(f"Camera Agent started: {camera_id} (mode={camera[0]})")

    try:
        while True:
            try:
                frame = read_camera_frame(camera)
            except requests.RequestException as exc:
                raise RuntimeError(f"เชื่อมต่อ HTTP Snapshot ไม่สำเร็จ: {type(exc).__name__}") from exc

            if frame is None:
                raise RuntimeError("ไม่ได้รับภาพจากกล้อง")

            now = time.time()
            if now - last_heartbeat >= 5:
                response = requests.post(
                    f"{server_url}/api/agent/heartbeat",
                    json={"camera_id": camera_id, "status": "online"},
                    headers=headers,
                    timeout=10,
                )
                response.raise_for_status()
                last_heartbeat = now

            result = model.track(frame, persist=True, conf=confidence, verbose=False)[0]
            if now - last_preview >= 0.8:
                preview = result.plot()
                height, width = preview.shape[:2]
                if width > 640:
                    preview = cv2.resize(preview, (640, int(height * 640 / width)))
                preview_ok, preview_jpg = cv2.imencode(".jpg", preview, [cv2.IMWRITE_JPEG_QUALITY, 55])
                if preview_ok:
                    preview_payload = {
                        "camera_id": camera_id,
                        "image_base64": base64.b64encode(preview_jpg.tobytes()).decode("ascii"),
                    }
                    preview_response = requests.post(
                        f"{server_url}/api/agent/preview",
                        json=preview_payload,
                        headers=headers,
                        timeout=10,
                    )
                    preview_response.raise_for_status()
                last_preview = now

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
                    timeout=15,
                )
                response.raise_for_status()
                last_sent[key] = now
                print(f"ส่งเหตุการณ์ {label} แล้ว (confidence={payload['confidence']:.2f})")
    finally:
        close_camera(camera)


if __name__ == "__main__":
    main()
