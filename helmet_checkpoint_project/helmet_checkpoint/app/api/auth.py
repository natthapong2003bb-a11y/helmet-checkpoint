import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify, session
from .. import db, limiter
from ..models import User
from ..services.user_service import verify_password, hash_password
from ..services.audit_service import audit
auth_bp = Blueprint("auth", __name__)

@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(username=str(data.get("username",""))).first()
    now = datetime.now(timezone.utc)
    if not user or not user.active:
        audit("LOGIN_FAILED","ไม่พบบัญชีผู้ใช้"); return jsonify(error="ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง"),401
    locked_until = user.locked_until
    if locked_until and locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    if locked_until and locked_until > now:
        seconds = int((locked_until-now).total_seconds())+1
        return jsonify(error="บัญชีถูกพักการเข้าสู่ระบบ", locked_seconds=seconds),423
    if not verify_password(str(data.get("password","")), user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= 3:
            user.failed_attempts = 0
            user.locked_until = now + timedelta(seconds=30)
        db.session.commit(); audit("LOGIN_FAILED","รหัสผ่านไม่ถูกต้อง")
        return jsonify(error="ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง", locked_seconds=30 if user.locked_until else 0),401
    user.failed_attempts=0; user.locked_until=None; db.session.commit()
    session.clear(); session.permanent=True
    session["user_id"]=user.id; session["username"]=user.username; session["role"]=user.role
    session["csrf_token"]=secrets.token_urlsafe(32)
    audit("LOGIN","เข้าสู่ระบบสำเร็จ")
    return jsonify(username=user.username,role=user.role,csrf_token=session["csrf_token"])

@auth_bp.post("/logout")
def logout():
    audit("LOGOUT","ออกจากระบบ"); session.clear()
    return jsonify(ok=True)

@auth_bp.get("/me")
def me():
    if "user_id" not in session: return jsonify(authenticated=False),401
    return jsonify(authenticated=True,username=session["username"],role=session["role"],csrf_token=session.get("csrf_token"))

@auth_bp.post("/password")
def change_password():
    if "user_id" not in session: return jsonify(error="กรุณาเข้าสู่ระบบ"),401
    data=request.get_json(silent=True) or {}
    user=User.query.get(session["user_id"])
    if not verify_password(data.get("current",""),user.password_hash): return jsonify(error="รหัสผ่านเดิมไม่ถูกต้อง"),400
    new=data.get("new","")
    if len(new)<8 or new!=data.get("confirm"): return jsonify(error="รหัสผ่านใหม่ต้องตรงกันและมีอย่างน้อย 8 ตัวอักษร"),400
    user.password_hash=hash_password(new); db.session.commit(); audit("PASSWORD_CHANGED","เปลี่ยนรหัสผ่าน")
    return jsonify(ok=True)
