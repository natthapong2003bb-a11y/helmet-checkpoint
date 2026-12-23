import hmac

from flask import Blueprint, current_app, jsonify, redirect, request, session, url_for

from ..models import DriveCredential
from ..services.google_drive import build_oauth_flow, cleanup_expired_evidence, save_credentials
from .common import admin_required

google_drive_bp = Blueprint("google_drive", __name__)


@google_drive_bp.get("/google-drive/status")
@admin_required
def status():
    row = DriveCredential.query.first()
    return jsonify(connected=bool(row), connected_at=row.connected_at.isoformat() if row and row.connected_at else None)


@google_drive_bp.get("/google-drive/connect")
@admin_required
def connect():
    try:
        flow = build_oauth_flow()
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        session["google_drive_oauth_state"] = state
        return redirect(authorization_url)
    except Exception as exc:
        current_app.logger.exception("เริ่ม Google OAuth ไม่สำเร็จ")
        return jsonify(error=str(exc)), 503


@google_drive_bp.get("/google-drive/callback")
def callback():
    expected_state = session.pop("google_drive_oauth_state", None)
    supplied_state = request.args.get("state")
    if not expected_state or not supplied_state or not hmac.compare_digest(expected_state, supplied_state):
        return jsonify(error="OAuth state ไม่ถูกต้องหรือหมดอายุ กรุณาเริ่มเชื่อมต่อใหม่"), 400
    if request.args.get("error"):
        return jsonify(error="ผู้ใช้ยกเลิกหรือ Google ปฏิเสธการอนุญาต", detail=request.args.get("error")), 400
    try:
        flow = build_oauth_flow(state=expected_state)
        flow.fetch_token(authorization_response=request.url)
        save_credentials(flow.credentials)
        return redirect("/?google_drive=connected")
    except Exception:
        current_app.logger.exception("Google OAuth callback ไม่สำเร็จ")
        return jsonify(error="เชื่อมต่อ Google Drive ไม่สำเร็จ กรุณาตรวจสอบ OAuth configuration และลองใหม่"), 400


@google_drive_bp.post("/google-drive/cleanup")
def cleanup():
    expected = current_app.config.get("EVIDENCE_CLEANUP_TOKEN", "")
    supplied = request.headers.get("Authorization", "")
    if not expected or not hmac.compare_digest(supplied, f"Bearer {expected}"):
        return jsonify(error="Unauthorized"), 401
    try:
        result = cleanup_expired_evidence()
        return jsonify(ok=True, **result)
    except Exception:
        current_app.logger.exception("Drive evidence cleanup failed")
        return jsonify(error="ลบภาพหลักฐานที่หมดอายุไม่สำเร็จ"), 503
