import io
from pathlib import Path

from flask import Blueprint, abort, current_app, jsonify, request, send_file

from .. import db
from ..models import Detection, EvidenceAsset
from ..services.audit_service import audit
from ..services.google_drive import download_evidence
from .common import login_required, admin_required

history_bp = Blueprint("history", __name__)


def local_evidence_path(row):
    """Return a safe local evidence path, or None for Agent/Drive evidence."""
    if not row.evidence_path:
        return None

    try:
        base = Path(current_app.config["EVIDENCE_DIR"]).resolve()
        path = Path(row.evidence_path).resolve()
    except (TypeError, ValueError, OSError):
        return None

    if base not in path.parents or not path.is_file():
        return None
    return path


def evidence_response(row, as_attachment=False):
    """Serve local evidence first, then retrieve Agent evidence from Google Drive."""
    path = local_evidence_path(row)
    filename = f"evidence_{row.id}.jpg"

    if path is not None:
        return send_file(
            path,
            mimetype="image/jpeg",
            as_attachment=as_attachment,
            download_name=filename if as_attachment else None,
            conditional=True,
        )

    try:
        image_bytes = download_evidence(row.id)
    except Exception:
        current_app.logger.exception(
            "ไม่สามารถดึงภาพหลักฐานจาก Google Drive ได้: detection_id=%s",
            row.id,
        )
        abort(503, description="ไม่สามารถเปิดภาพจาก Google Drive ได้ในขณะนี้")

    if not image_bytes:
        abort(404, description="ไม่พบภาพหลักฐานของเหตุการณ์นี้")

    return send_file(
        io.BytesIO(image_bytes),
        mimetype="image/jpeg",
        as_attachment=as_attachment,
        download_name=filename if as_attachment else None,
        max_age=0,
    )


@history_bp.get("/history")
@login_required
def history():
    query = Detection.query
    camera_id = request.args.get("camera")
    class_name = request.args.get("class")

    if camera_id:
        query = query.filter_by(camera_id=camera_id)
    if class_name:
        query = query.filter_by(class_name=class_name)

    try:
        confidence = float(request.args.get("confidence", 0))
        query = query.filter(Detection.confidence >= confidence)
        page = max(1, int(request.args.get("page", 1)))
        size = min(100, max(1, int(request.args.get("size", 20))))
    except ValueError:
        return jsonify(error="ค่าตัวกรองไม่ถูกต้อง"), 400

    total = query.count()
    rows = (
        query.order_by(Detection.occurred_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )

    row_ids = [row.id for row in rows]
    drive_evidence_ids = set()
    if row_ids:
        drive_evidence_ids = {
            detection_id
            for (detection_id,) in (
                db.session.query(EvidenceAsset.detection_id)
                .filter(
                    EvidenceAsset.detection_id.in_(row_ids),
                    EvidenceAsset.deleted_at.is_(None),
                )
                .all()
            )
        }

    items = []
    for row in rows:
        items.append({
            "id": row.id,
            "camera_id": row.camera_id,
            "camera_name": row.camera_name,
            "class_name": row.class_name,
            "confidence": row.confidence,
            "time": row.occurred_at.isoformat(),
            "thumbnail": f"/api/history/{row.id}/thumbnail",
            "has_evidence": bool(local_evidence_path(row)) or row.id in drive_evidence_ids,
        })

    return jsonify(total=total, page=page, size=size, items=items)


@history_bp.get("/history/<int:item_id>/thumbnail")
@login_required
def thumbnail(item_id):
    row = Detection.query.get_or_404(item_id)
    return evidence_response(row)


@history_bp.get("/history/<int:item_id>/download")
@admin_required
def download(item_id):
    row = Detection.query.get_or_404(item_id)
    audit("EVIDENCE_DOWNLOAD", f"id={item_id}")
    return evidence_response(row, as_attachment=True)


@history_bp.delete("/history/<int:item_id>")
@admin_required
def delete(item_id):
    row = Detection.query.get_or_404(item_id)
    path = local_evidence_path(row)

    db.session.delete(row)
    db.session.commit()

    if path and path.exists():
        path.unlink()

    audit("DETECTION_DELETE", f"id={item_id}")
    return jsonify(ok=True)
