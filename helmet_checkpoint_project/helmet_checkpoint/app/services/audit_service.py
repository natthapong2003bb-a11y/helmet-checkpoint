from flask import request, session
from .. import db
from ..models import AuditLog

def audit(action, detail=""):
    try:
        db.session.add(AuditLog(username=session.get("username", "ไม่ทราบผู้ใช้"), action=action,
                                detail=str(detail)[:2000], ip_address=request.remote_addr or ""))
        db.session.commit()
    except Exception:
        db.session.rollback()
