import cv2
import time
from flask import Blueprint, Response, jsonify
from .common import login_required, admin_required
from ..services.camera_manager import camera_manager
from ..services.agent_stream import get_frame, get_frame_status

cameras_bp = Blueprint("cameras", __name__)


@cameras_bp.get("/cameras")
@login_required
def cameras():
    cameras = camera_manager.status()
    for camera in cameras:
        frame_status = get_frame_status(camera["id"])
        is_agent = camera_manager.configs.get(camera["id"], {}).get("mode") == "agent"
        camera["preview_online"] = frame_status["available"] if is_agent else camera.get("online", False)
        camera["preview_age_seconds"] = frame_status["age_seconds"]
    return jsonify(cameras=cameras)


@cameras_bp.get("/cameras/<camera_id>/stream")
@login_required
def stream(camera_id):
    worker = camera_manager.get(camera_id)

    def generate():
        frame_interval = 0.15
        while True:
            started = time.monotonic()
            if worker:
                frame = worker.get_frame()
                if frame is None:
                    time.sleep(0.2)
                    continue
                ok, buf = cv2.imencode(
                    ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75]
                )
                if ok:
                    yield b"--frame\\r\\nContent-Type: image/jpeg\\r\\n\\r\\n" + buf.tobytes() + b"\\r\\n"
            else:
                frame_bytes = get_frame(camera_id)
                if frame_bytes is None:
                    time.sleep(0.2)
                    continue
                yield b"--frame\\r\\nContent-Type: image/jpeg\\r\\n\\r\\n" + frame_bytes + b"\\r\\n"

            remaining = frame_interval - (time.monotonic() - started)
            if remaining > 0:
                time.sleep(remaining)

    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@cameras_bp.post("/cameras/<camera_id>/reconnect")
@admin_required
def reconnect(camera_id):
    worker = camera_manager.get(camera_id)
    if not worker:
        return jsonify(error="กล้องนี้เชื่อมต่อผ่าน Camera Agent ให้เริ่ม Agent จากเครื่องกลาง"), 409
    worker.stop()
    worker.start()
    return jsonify(ok=True)
