import os
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.getenv("DATA_DIR", APP_ROOT / "data")).expanduser().resolve()


def configured_path(name, default):
    return Path(os.getenv(name, str(default))).expanduser().resolve()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-this-secret")
    CAMERA_AGENT_TOKEN = os.getenv("CAMERA_AGENT_TOKEN", "")
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "https://helmet-checkpoint-v2.onrender.com/api/google-drive/callback")
    GOOGLE_TOKEN_ENCRYPTION_KEY = os.getenv("GOOGLE_TOKEN_ENCRYPTION_KEY", "")
    EVIDENCE_CLEANUP_TOKEN = os.getenv("EVIDENCE_CLEANUP_TOKEN", "")
    def database_uri():
        uri = os.getenv("DATABASE_URL", "").strip()
        if not uri:
            return f"sqlite:///{(DATA_DIR / 'db' / 'helmet.db').as_posix()}"
        # Render/Supabase commonly provide postgres:// or postgresql:// URLs.
        # Explicitly select psycopg 3 so SQLAlchemy can load the PostgreSQL driver.
        if uri.startswith("postgres://"):
            uri = uri.replace("postgres://", "postgresql+psycopg://", 1)
        elif uri.startswith("postgresql://"):
            uri = uri.replace("postgresql://", "postgresql+psycopg://", 1)
        return uri

    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = int(os.getenv("SESSION_HOURS", "8")) * 3600
    DATA_DIR = DATA_DIR
    EVIDENCE_DIR = str(configured_path("EVIDENCE_DIR", DATA_DIR / "evidence"))
    LOG_DIR = str(configured_path("LOG_DIR", DATA_DIR / "logs"))
    BACKUP_DIR = str(configured_path("BACKUP_DIR", DATA_DIR / "backups"))
    MODEL_PATH = str(configured_path("MODEL_PATH", DATA_DIR / "model" / "best.pt"))
    CAMERA_CONFIG = str(configured_path("CAMERA_CONFIG", DATA_DIR / "cameras.json"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "50")) * 1024 * 1024
