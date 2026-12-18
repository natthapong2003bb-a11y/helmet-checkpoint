from pathlib import Path
from flask import Blueprint, jsonify, request, send_file, abort, current_app
from ..models import Detection
from ..services.audit_service import audit
from .common import login_required, admin_required
history_bp=Blueprint("history",__name__)

@history_bp.get("/history")
@login_required
def history():
    q=Detection.query
    cam=request.args.get("camera")
    cls=request.args.get("class")
    if cam: q=q.filter_by(camera_id=cam)
    if cls: q=q.filter_by(class_name=cls)
    try:
        conf=float(request.args.get("confidence",0))
        q=q.filter(Detection.confidence>=conf)
    except ValueError: return jsonify(error="ค่า Confidence ไม่ถูกต้อง"),400
    page=max(1,int(request.args.get("page",1))); size=min(100,max(1,int(request.args.get("size",20))))
    total=q.count(); rows=q.order_by(Detection.occurred_at.desc()).offset((page-1)*size).limit(size).all()
    return jsonify(total=total,page=page,size=size,items=[{"id":x.id,"camera_id":x.camera_id,"camera_name":x.camera_name,
      "class_name":x.class_name,"confidence":x.confidence,"time":x.occurred_at.isoformat(),"thumbnail":f"/api/history/{x.id}/thumbnail"} for x in rows])

def safe_evidence(row):
    base=Path(current_app.config["EVIDENCE_DIR"]).resolve()
    path=Path(row.evidence_path).resolve()
    if base not in path.parents or not path.is_file(): abort(404)
    return path

@history_bp.get("/history/<int:item_id>/thumbnail")
@login_required
def thumbnail(item_id):
    row=Detection.query.get_or_404(item_id); return send_file(safe_evidence(row),mimetype="image/jpeg")

@history_bp.get("/history/<int:item_id>/download")
@admin_required
def download(item_id):
    row=Detection.query.get_or_404(item_id); audit("EVIDENCE_DOWNLOAD",f"id={item_id}")
    return send_file(safe_evidence(row),as_attachment=True,download_name=f"evidence_{item_id}.jpg")

@history_bp.delete("/history/<int:item_id>")
@admin_required
def delete(item_id):
    row=Detection.query.get_or_404(item_id); path=row.evidence_path
    from .. import db
    db.session.delete(row); db.session.commit()
    try: safe=Path(path).resolve(); base=Path(current_app.config["EVIDENCE_DIR"]).resolve()
    except Exception: safe=None
    if safe and base in safe.parents and safe.exists(): safe.unlink()
    audit("DETECTION_DELETE",f"id={item_id}")
    return jsonify(ok=True)
