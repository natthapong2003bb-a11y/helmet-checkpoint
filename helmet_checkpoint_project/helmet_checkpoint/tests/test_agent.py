import base64

import cv2
import numpy as np

from app import db
from app.models import Detection


def auth_headers():
    return {"Authorization": "Bearer test-agent-token"}


def test_agent_requires_token(client):
    response = client.post("/api/agent/heartbeat", json={"camera_id": "CAM_01"})
    assert response.status_code == 401


def test_agent_heartbeat_updates_camera_status(client):
    response = client.post(
        "/api/agent/heartbeat",
        json={"camera_id": "CAM_01"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    assert client.get("/health").json["camera_agent_configured"] is True


def test_agent_offline_heartbeat_is_respected(client):
    response = client.post(
        "/api/agent/heartbeat",
        json={"camera_id": "CAM_01", "status": "offline"},
        headers=auth_headers(),
    )
    assert response.status_code == 200


def test_agent_event_saves_detection_and_evidence(client, monkeypatch):
    monkeypatch.setattr("app.api.agent.upload_evidence", lambda *args, **kwargs: None)
    image = np.zeros((32, 32, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", image)
    assert ok
    response = client.post(
        "/api/agent/events",
        json={
            "camera_id": "CAM_01",
            "class_name": "no_helmet",
            "confidence": 0.91,
            "track_id": "person-1",
            "image_base64": base64.b64encode(encoded.tobytes()).decode("ascii"),
        },
        headers=auth_headers(),
    )

    assert response.status_code == 201
    with client.application.app_context():
        row = db.session.get(Detection, response.json["id"])
        assert row is not None
        assert row.class_name == "no_helmet"
        assert row.evidence_path is None


def test_agent_accepts_model_with_helmet_label(client):
    response = client.post(
        "/api/agent/events",
        json={
            "camera_id": "CAM_01",
            "class_name": "with_helmet",
            "confidence": 0.94,
            "track_id": "person-2",
        },
        headers=auth_headers(),
    )

    assert response.status_code == 201
    with client.application.app_context():
        row = db.session.get(Detection, response.json["id"])
        assert row.class_name == "helmet"
        assert row.evidence_path is None
