import json
import sys
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from app import create_app, db


@pytest.fixture
def client(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)
    (data_dir / "cameras.json").write_text(json.dumps([{
        "id": "CAM_01",
        "name": "Test Camera",
        "mode": "agent",
        "source": "agent://CAM_01",
        "enabled": True,
    }]), encoding="utf-8")
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "CAMERA_AGENT_TOKEN": "test-agent-token",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "test.db"),
        "DATA_DIR": data_dir,
        "EVIDENCE_DIR": str(data_dir / "evidence"),
        "LOG_DIR": str(data_dir / "logs"),
        "BACKUP_DIR": str(data_dir / "backups"),
        "CAMERA_CONFIG": str(data_dir / "cameras.json"),
        "MODEL_PATH": str(data_dir / "model" / "missing.pt"),
    })
    with app.test_client() as test_client:
        with app.app_context():
            db.create_all()
        yield test_client
