import csv, io, os, shutil, sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from flask import Blueprint, jsonify, request, current_app, send_file
from .. import db
from ..models import User, AuditLog, Detection
from ..services.user_service import hash_password
from ..services.audit_service import audit
from .common import admin_required
admin_bp=Blueprint("admin",__name__)

@admin_bp.get("/admin/audit")
@admin_required
def audit_list():
    rows=AuditLog.query.order_by(AuditLog.id.desc()).limit(500).all()
    return jsonify(items=[{"id":x.id,"username":x.username,"action":x.action,"detail":x.detail,"ip":x.ip_address,"time":x.created_at.isoformat()} for x in rows])

@admin_bp.post("/admin/users/<int:user_id>/password")
@admin_required
def reset_user_password(user_id):
    user=User.query.get_or_404(user_id); pw=(request.get_json(silent=True) or {}).get("password","")
    if len(pw)<8: return jsonify(error="รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร"),400
    user.password_hash=hash_password(pw); db.session.commit(); audit("USER_PASSWORD_RESET",user.username)
    return jsonify(ok=True)

@admin_bp.get("/admin/users")
@admin_required
def users():
    return jsonify(items=[{"id":u.id,"username":u.username,"role":u.role,"locked":bool(u.locked_until)} for u in User.query.order_by(User.role).all()])

@admin_bp.delete("/admin/audit")
@admin_required
def clear_audit():
    AuditLog.query.delete(); db.session.commit(); audit("AUDIT_CLEAR","ล้างประวัติ Audit log")
    return jsonify(ok=True)

@admin_bp.get("/admin/report.csv")
@admin_required
def report_csv():
    query = Detection.query
    camera_id = request.args.get("camera", "").strip()
    class_name = request.args.get("class", "").strip()
    start_raw = request.args.get("from", "").strip()
    end_raw = request.args.get("to", "").strip()
    try:
        if class_name and class_name not in ("no_helmet", "helmet", "motorcycle"):
            raise ValueError("class")
        if camera_id:
            query = query.filter_by(camera_id=camera_id)
        if class_name:
            query = query.filter_by(class_name=class_name)
        campus_tz = ZoneInfo("Asia/Bangkok")
        if start_raw:
            day = datetime.strptime(start_raw, "%Y-%m-%d").date()
            start = datetime.combine(day, datetime.min.time(), tzinfo=campus_tz).astimezone(timezone.utc)
            query = query.filter(Detection.occurred_at >= start)
        if end_raw:
            day = datetime.strptime(end_raw, "%Y-%m-%d").date()
            end = (datetime.combine(day, datetime.min.time(), tzinfo=campus_tz) + timedelta(days=1)).astimezone(timezone.utc)
            query = query.filter(Detection.occurred_at < end)
        if start_raw and end_raw and start_raw > end_raw:
            raise ValueError("date range")
    except ValueError:
        return jsonify(error="ค่าตัวกรองรายงานไม่ถูกต้อง"), 400

    output=io.StringIO(); writer=csv.writer(output)
    writer.writerow(["รหัส","กล้อง","คลาส","ความมั่นใจ","เวลา"])
    class_labels = {"no_helmet": "ไม่สวมหมวก", "helmet": "สวมหมวก", "motorcycle": "รถจักรยานยนต์"}
    for x in query.order_by(Detection.occurred_at.desc()).all():
        writer.writerow([x.id, x.camera_name, class_labels.get(x.class_name, x.class_name),
                         x.confidence, x.occurred_at.isoformat()])
    audit("REPORT_EXPORT","ส่งออกรายงาน CSV")
    from flask import Response
    return Response("\ufeff"+output.getvalue(),mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition":"attachment; filename=detection_report.csv"})

@admin_bp.get("/admin/system")
@admin_required
def system_status():
    import psutil
    usage=psutil.disk_usage(current_app.config["EVIDENCE_DIR"])
    return jsonify(cpu=psutil.cpu_percent(),ram=psutil.virtual_memory().percent,disk_free_gb=round(usage.free/1024**3,2),
                   model=os.getenv("MODEL_PATH"),db_size=Path("data/db/helmet.db").stat().st_size if Path("data/db/helmet.db").exists() else 0)

@admin_bp.post("/admin/backup")
@admin_required
def backup():
    from datetime import datetime
    src=Path("data/db/helmet.db"); dest=Path(current_app.config["BACKUP_DIR"])/f"helmet_{datetime.now():%Y%m%d_%H%M%S}.db"
    dest.parent.mkdir(parents=True,exist_ok=True)
    if src.exists(): shutil.copy2(src,dest)
    audit("DATABASE_BACKUP",dest.name)
    return jsonify(file=dest.name)
