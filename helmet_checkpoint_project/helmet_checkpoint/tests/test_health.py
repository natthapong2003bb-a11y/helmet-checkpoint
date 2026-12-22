def test_health_reports_model_file_state(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"
    assert response.json["service"] == "helmet-checkpoint"
    assert response.json["model_file_present"] is False


def test_security_headers_disable_browser_camera_by_default(client):
    response = client.get("/health")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Permissions-Policy"] == "camera=(), microphone=()"
