from flask import Blueprint, jsonify
from datetime import datetime, timezone, timedelta
from ..models import Detection
from .common import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/dashboard")
@login_required
def dashboard():
    today = datetime.now(timezone.utc).date()
    start_of_day = datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)
    end_of_day = start_of_day + timedelta(days=1)

    # Use a timestamp range instead of comparing DATE(...) with a string.
    # This works consistently with PostgreSQL and SQLite and can use the
    # occurred_at index.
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
                "class_name": x.class_name,
                "confidence": x.confidence,
                "time": x.occurred_at.isoformat(),
            }
            for x in Detection.query.order_by(Detection.id.desc()).limit(8)
        ],
    )
