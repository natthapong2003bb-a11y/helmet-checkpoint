from flask import Blueprint, jsonify
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from ..models import Detection
from .common import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/dashboard")
@login_required
def dashboard():
    # Dashboard "today" follows the campus timezone, not the server's UTC date.
    campus_tz = ZoneInfo("Asia/Bangkok")
    local_start = datetime.combine(
        datetime.now(campus_tz).date(),
        datetime.min.time(),
        tzinfo=campus_tz,
    )
    start_of_day = local_start.astimezone(timezone.utc)
    end_of_day = (local_start + timedelta(days=1)).astimezone(timezone.utc)

    rows = (
        Detection.query
        .filter(
            Detection.occurred_at >= start_of_day,
            Detection.occurred_at < end_of_day,
        )
        .all()
    )

    no_helmet = sum(x.class_name == "no_helmet" for x in rows)
    return jsonify(
        summary={
            "today": len(rows),
            "no_helmet": no_helmet,
            "helmet": sum(x.class_name == "helmet" for x in rows),
            "motorcycle": sum(x.class_name == "motorcycle" for x in rows),
            "ratio": round(100 * no_helmet / len(rows), 1) if rows else 0,
        },
        recent=[
            {
                "id": x.id,
                "camera": x.camera_name,
                "camera_id": x.camera_id,
                "class_name": x.class_name,
                "confidence": x.confidence,
                "time": x.occurred_at.isoformat(),
            }
            for x in Detection.query.order_by(Detection.occurred_at.desc()).limit(8)
        ],
    )
