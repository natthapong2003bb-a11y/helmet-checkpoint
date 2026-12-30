from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app import db
from app.models import Detection, User
from app.services.user_service import hash_password


def test_dashboard_uses_bangkok_calendar_day(client):
    with client.application.app_context():
        db.session.add(
            User(
                username="dashboard-admin",
                password_hash=hash_password("password123"),
                role="admin",
            )
        )
        campus_tz = ZoneInfo("Asia/Bangkok")
        local_start = datetime.combine(
            datetime.now(campus_tz).date(),
            datetime.min.time(),
            tzinfo=campus_tz,
        )
        db.session.add_all(
            [
                Detection(
                    camera_id="CAM_01",
                    camera_name="Test Camera",
                    class_name="no_helmet",
                    confidence=0.91,
                    occurred_at=(local_start + timedelta(minutes=10)).astimezone(timezone.utc),
                ),
                Detection(
                    camera_id="CAM_01",
                    camera_name="Test Camera",
                    class_name="helmet",
                    confidence=0.95,
                    occurred_at=(local_start - timedelta(minutes=10)).astimezone(timezone.utc),
                ),
            ]
        )
        db.session.commit()

    login = client.post(
        "/api/login",
        json={"username": "dashboard-admin", "password": "password123"},
    )
    assert login.status_code == 200

    response = client.get("/api/dashboard")
    assert response.status_code == 200
    assert response.json["summary"]["today"] == 1
    assert response.json["summary"]["no_helmet"] == 1
    assert response.json["summary"]["ratio"] == 100
