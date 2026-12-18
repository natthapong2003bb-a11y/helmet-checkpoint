from flask import Blueprint, jsonify
from sqlalchemy import func
from datetime import datetime, timezone
from .. import db
from ..models import Detection
from .common import login_required
dashboard_bp=Blueprint("dashboard",__name__)

@dashboard_bp.get("/dashboard")
@login_required
def dashboard():
    today=datetime.now(timezone.utc).date()
    rows=Detection.query.filter(func.date(Detection.occurred_at)==today.isoformat()).all()
    return jsonify(summary={"today":len(rows),"no_helmet":sum(x.class_name=="no_helmet" for x in rows),
      "helmet":sum(x.class_name=="helmet" for x in rows),"motorcycle":sum(x.class_name=="motorcycle" for x in rows),
      "ratio":round(100*sum(x.class_name=="no_helmet" for x in rows)/len(rows),1) if rows else 0},
      recent=[{"id":x.id,"camera":x.camera_name,"class_name":x.class_name,"confidence":x.confidence,"time":x.occurred_at.isoformat()} for x in Detection.query.order_by(Detection.id.desc()).limit(8)])
