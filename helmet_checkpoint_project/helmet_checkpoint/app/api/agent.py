import base64
import binascii
import hmac
import math
from datetime import datetime, timezone

import cv2
import numpy as np
from flask import Blueprint, current_app, jsonify, request

from .. import db
from ..models import Detection
from ..services.google_drive import upload_evidence
from ..services.camera_manager import camera_manager
from ..services.agent_stream import save_frame
from ..services.event_bus import publish

agent_bp = Blueprint("agent", __name__)


def authorized_agent():
    expected = current_app.config.get("CAMERA_AGENT_TOKEN", "")
    supplied = request.headers.get("Authorization", "")
    return bool(expected) and hmac.compare_digest(supplied, f"Bearer {expected}")


def camera_config(camera_id):
    return camera_manager.configs.get(camera_id)


def parse_agent_request():
    if not current_app.config.get("CAMERA_AGENT_TOKEN"):
        return None, (jsonify(error="ยังไม่ได้ตั้งค่า CAMERA_AGENT_TOKEN บนเซิร์ฟเวอร์"), 503)
    if not authorized_agent():
        return None, (jsonify(error="ไม่มีสิทธิ์เชื่อมต่อ Camera Agent"), 401)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, (jsonify(error="รูปแบบ JSON ไม่ถูกต้อง"), 400)
    camera_id = str(payload.get("camera_id", "")).strip()
    config = camera_config(camera_id)
    if not config or config.get("mode") != "agent":
        return None, (jsonify(error="ไม่พบ Camera Agent ID ที่ลงทะเบียนไว้"), 404)
    return (payload, config), None


@agent_bp.post("/agent/preview")
def receive_preview():
    parsed, error = parse_agent_request()
    if error:
        return error
    payload, _config = parsed
    encoded = payload.get("image_base64")
    if not isinstance(encoded, str) or not encoded:
        return jsonify(error="ต้องแนบ image_base64"), 400
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        return jsonify(error="ข้อมูลภาพ Base64 ไม่ถูกต้อง"), 400
    if len(raw) > 1024 * 1024:
        return jsonify(error="ภาพตัวอย่างต้องมีขนาดไม่เกิน 1 MB"), 413
    image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return jsonify(error="ข้อมูลไม่ใช่ภาพ JPEG ที่รองรับ"), 400
    save_frame(payload["camera_id"], raw)
    camera_manager.update_agent_status(payload["camera_id"], {
        "online": True,
        "last_frame": datetime.now(timezone.utc).isoformat(),
        "preview_available": True,
        "message": "ได้รับภาพสดจาก Camera Agent",
    })
    return jsonify(ok=True)


@agent_bp.post("/agent/heartbeat")
def heartbeat():
    parsed, error = parse_agent_request()
    if error:
        return error
    payload, _config = parsed
    agent_state = str(payload.get("status", "online")).lower()
    if agent_state not in ("online", "offline"):
        return jsonify(error="status ต้องเป็น online หรือ offline"), 400
    online = agent_state == "online"
    camera_manager.update_agent_status(payload["camera_id"], {
        "online": online, "fps": 0,
        "last_heartbeat": datetime.now(timezone.utc).isoformat(),
        "reconnects": 0,
        "message": "Camera Agent เชื่อมต่อแล้ว" if online else "Camera Agent แจ้งว่ากล้องออฟไลน์",
    })
    publish({"type": "camera_status", "camera_id": payload["camera_id"], "status": agent_state})
    return jsonify(ok=True, camera_id=payload["camera_id"])


@agent_bp.post("/agent/events")
def receive_event():
    parsed, error = parse_agent_request()
    if error:
        return error
    payload, config = parsed
    raw_class_name = str(payload.get("class_name", "")).strip().lower().replace("-", "_").replace(" ", "_")
    class_aliases = {"with_helmet": "helmet", "nohelmet": "no_helmet", "without_helmet": "no_helmet"}
    class_name = class_aliases.get(raw_class_name, raw_class_name)
    if class_name not in ("no_helmet", "helmet", "motorcycle"):
        return jsonify(error="class_name ไม่ถูกต้อง"), 400
    try:
        confidence = float(payload.get("confidence"))
    except (TypeError, ValueError):
        return jsonify(error="confidence ต้องเป็นตัวเลขระหว่าง 0 ถึง 1"), 400
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        return jsonify(error="confidence ต้องอยู่ระหว่าง 0 ถึง 1"), 400

    evidence_bytes = None
    encoded_image = payload.get("image_base64")
    if encoded_image:
        try:
            raw = base64.b64decode(encoded_image, validate=True)
        except (binascii.Error, ValueError):
            return jsonify(error="ข้อมูลภาพ Base64 ไม่ถูกต้อง"), 400
        if len(raw) > 4 * 1024 * 1024:
            return jsonify(error="ไฟล์ภาพต้องมีขนาดไม่เกิน 4 MB"), 413
        image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return jsonify(error="ไฟล์ภาพไม่ใช่ภาพที่รองรับ"), 400
        if class_name != "no_helmet":
            return jsonify(error="ระบบรับภาพหลักฐานเฉพาะเหตุการณ์ no_helmet เท่านั้น"), 400
        evidence_bytes = raw
    elif class_name == "no_helmet":
        return jsonify(error="เหตุการณ์ no_helmet ต้องแนบ image_base64 เพื่อเก็บหลักฐาน"), 400

    row = Detection(camera_id=payload["camera_id"], camera_name=config.get("name"),
                    class_name=class_name, confidence=confidence, evidence_path=None,
                    track_id=str(payload.get("track_id") or ""))
    try:
        db.session.add(row)
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("บันทึก metadata เหตุการณ์ตรวจจับไม่สำเร็จ")
        return jsonify(error="บันทึกข้อมูลเหตุการณ์ไม่สำเร็จ"), 503

    evidence_uploaded = False
    evidence_error = None
    if class_name == "no_helmet":
        try:
            upload_evidence(evidence_bytes, detection_id=row.id, camera_id=payload["camera_id"], track_id=payload.get("track_id"))
            db.session.commit()
            evidence_uploaded = True
        except Exception:
            db.session.rollback()
            evidence_error = "อัปโหลดภาพหลักฐานไป Google Drive ไม่สำเร็จ"
            current_app.logger.exception("เก็บ metadata เหตุการณ์ %s แล้ว แต่อัปโหลดภาพหลักฐานไม่สำเร็จ", row.id)

    camera_manager.update_agent_status(payload["camera_id"], {
        "online": True, "fps": 0,
        "last_frame": datetime.now(timezone.utc).isoformat(),
        "reconnects": 0, "message": "กำลังส่งข้อมูลตรวจจับ",
    })
    publish({"type": "detection", "id": row.id, "camera_id": row.camera_id,
             "camera_name": row.camera_name, "class_name": row.class_name,
             "confidence": row.confidence, "occurred_at": row.occurred_at.isoformat(), "image": None})
    response = {"ok": True, "id": row.id, "evidence_uploaded": evidence_uploaded}
    if evidence_error:
        response["evidence_error"] = evidence_error
    return jsonify(response), 201
