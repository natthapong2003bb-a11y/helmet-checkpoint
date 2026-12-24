import cv2
import time
from flask import Blueprint, Response, jsonify
from .common import login_required, admin_required
from ..services.camera_manager import camera_manager
from ..services.agent_stream import get_frame

cameras_bp = Blueprint("cameras", __name__)


@cameras_bp.get("/cameras")
@login_required
def cameras():
    return jsonify(cameras=camera_manager.status())


@cameras_bp.get("/cameras/<camera_id>/stream")
@login_required
def stream(camera_id):
    worker = camera_manager.get(camera_id)

    def generate():
        while True:
            if worker:
                frame = worker.get_frame()
                if frame is None:
                    time.sleep(.2)
                    continue
                ok, buf = cv2.imencode(".jpg", frame)
                if ok:
                    yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + buf.tobytes() + b"\r\n"
            else:
                frame_bytes = get_frame(camera_id)
                if frame_bytes is None:
                    time.sleep(.5)
                    continue
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
                time.sleep(.8)

    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")


@cameras_bp.post("/cameras/<camera_id>/reconnect")
@admin_required
def reconnect(camera_id):
    worker = camera_manager.get(camera_id)
    if not worker:
        return jsonify(error="กล้องนี้เชื่อมต่อผ่าน Camera Agent ให้เริ่ม Agent จากเครื่องกลาง"), 409
    worker.stop()
    worker.start()
    return jsonify(ok=True)
