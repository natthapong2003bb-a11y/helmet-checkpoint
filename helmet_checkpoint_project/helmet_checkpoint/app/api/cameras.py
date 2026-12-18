import cv2, time
from flask import Blueprint, Response, jsonify, abort
from .common import login_required, admin_required
from ..services.camera_manager import camera_manager
cameras_bp=Blueprint("cameras",__name__)

@cameras_bp.get("/cameras")
@login_required
def cameras():
    return jsonify(cameras=camera_manager.status())

@cameras_bp.get("/cameras/<camera_id>/stream")
@login_required
def stream(camera_id):
    worker=camera_manager.get(camera_id)
    if not worker: return jsonify(error="ไม่พบกล้องหรือกล้องยังไม่ได้เปิดใช้งาน"),404
    def generate():
        while True:
            frame=worker.get_frame()
            if frame is None: time.sleep(.2); continue
            ok,buf=cv2.imencode(".jpg",frame)
            if ok: yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"+buf.tobytes()+b"\r\n"
            time.sleep(.04)
    return Response(generate(),mimetype="multipart/x-mixed-replace; boundary=frame")

@cameras_bp.post("/cameras/<camera_id>/reconnect")
@admin_required
def reconnect(camera_id):
    worker=camera_manager.get(camera_id)
    if not worker: return jsonify(error="ไม่พบกล้อง"),404
    worker.stop(); worker.start()
    return jsonify(ok=True)
