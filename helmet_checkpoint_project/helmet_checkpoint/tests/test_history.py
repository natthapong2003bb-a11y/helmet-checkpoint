import cv2
import numpy as np

from app import db
from app.models import Detection, EvidenceAsset, User
from app.services.user_service import hash_password


def login_admin(client):
    with client.application.app_context():
        db.session.add(
            User(
                username="history-admin",
                password_hash=hash_password("password123"),
                role="admin",
            )
        )
        db.session.commit()

    response = client.post(
        "/api/login",
        json={"username": "history-admin", "password": "password123"},
    )
    assert response.status_code == 200


def test_thumbnail_downloads_agent_evidence_from_google_drive(client, monkeypatch):
    login_admin(client)
    image = np.zeros((32, 48, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", image)
    assert ok
    image_bytes = encoded.tobytes()

    with client.application.app_context():
        detection = Detection(
            camera_id="CAM_01",
            camera_name="Test Camera",
            class_name="no_helmet",
            confidence=0.91,
            evidence_path=None,
            track_id="person-1",
        )
        db.session.add(detection)
        db.session.flush()
        db.session.add(
            EvidenceAsset(
                detection_id=detection.id,
                drive_file_id="drive-file-test-1",
                drive_file_name="helmet-test.jpg",
            )
        )
        db.session.commit()
        detection_id = detection.id

    monkeypatch.setattr(
        "app.api.history.download_evidence",
        lambda requested_id: image_bytes if requested_id == detection_id else None,
    )

    response = client.get(f"/api/history/{detection_id}/thumbnail")
    assert response.status_code == 200
    assert response.mimetype == "image/jpeg"
    assert response.data == image_bytes

    history_response = client.get("/api/history")
    assert history_response.status_code == 200
    assert history_response.json["items"][0]["has_evidence"] is True


def test_history_marks_helmet_event_without_evidence(client):
    login_admin(client)

    with client.application.app_context():
        detection = Detection(
            camera_id="CAM_01",
            camera_name="Test Camera",
            class_name="helmet",
            confidence=0.95,
            evidence_path=None,
            track_id="person-2",
        )
        db.session.add(detection)
        db.session.commit()
        detection_id = detection.id

    history_response = client.get("/api/history")
    assert history_response.status_code == 200
    assert history_response.json["items"][0]["has_evidence"] is False

    thumbnail_response = client.get(f"/api/history/{detection_id}/thumbnail")
    assert thumbnail_response.status_code == 404



def test_history_filters_by_bangkok_date_and_confidence(client):
    from datetime import datetime, timezone

    login_admin(client)
    with client.application.app_context():
        rows = [
            Detection(
                camera_id="CAM_01",
                camera_name="Test Camera",
                class_name="no_helmet",
                confidence=0.91,
                evidence_path=None,
                occurred_at=datetime(2026, 12, 29, 16, 59, tzinfo=timezone.utc),
            ),
            Detection(
                camera_id="CAM_01",
                camera_name="Test Camera",
                class_name="no_helmet",
                confidence=0.88,
                evidence_path=None,
                occurred_at=datetime(2026, 12, 29, 17, 5, tzinfo=timezone.utc),
            ),
            Detection(
                camera_id="CAM_01",
                camera_name="Test Camera",
                class_name="no_helmet",
                confidence=0.40,
                evidence_path=None,
                occurred_at=datetime(2026, 12, 29, 17, 10, tzinfo=timezone.utc),
            ),
        ]
        db.session.add_all(rows)
        db.session.commit()

    response = client.get(
        "/api/history?from=2026-12-30&to=2026-12-30&confidence=0.5"
    )
    assert response.status_code == 200
    assert response.json["total"] == 1
    assert response.json["items"][0]["confidence"] == 0.88
