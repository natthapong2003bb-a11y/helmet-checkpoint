import os
from pathlib import Path

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-this-secret")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///../data/db/helmet.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = int(os.getenv("SESSION_HOURS", "8")) * 3600
    EVIDENCE_DIR = os.getenv("EVIDENCE_DIR", "data/evidence")
    LOG_DIR = os.getenv("LOG_DIR", "data/logs")
    BACKUP_DIR = os.getenv("BACKUP_DIR", "data/backups")
    MODEL_PATH = os.getenv("MODEL_PATH", "data/model/best.pt")
    CAMERA_CONFIG = os.getenv("CAMERA_CONFIG", "data/cameras.json")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "50")) * 1024 * 1024
