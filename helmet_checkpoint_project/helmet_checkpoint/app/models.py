from datetime import datetime, timezone
from . import db

def now_utc():
    return datetime.now(timezone.utc)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False)
    failed_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime(timezone=True))
    active = db.Column(db.Boolean, default=True)

class Detection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    camera_id = db.Column(db.String(20), index=True, nullable=False)
    camera_name = db.Column(db.String(100))
    class_name = db.Column(db.String(30), index=True, nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    evidence_path = db.Column(db.String(500))
    occurred_at = db.Column(db.DateTime(timezone=True), default=now_utc, index=True)
    track_id = db.Column(db.String(50))

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40))
    action = db.Column(db.String(80), nullable=False)
    detail = db.Column(db.Text)
    ip_address = db.Column(db.String(64))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, index=True)

class WebEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(30), nullable=False)
    payload = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc)


class DriveCredential(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    encrypted_credentials = db.Column(db.Text, nullable=False)
    connected_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)


class EvidenceAsset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    detection_id = db.Column(db.Integer, db.ForeignKey('detection.id'), nullable=False, index=True)
    drive_file_id = db.Column(db.String(200), unique=True, nullable=False)
    drive_file_name = db.Column(db.String(255))
    uploaded_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False, index=True)
    deleted_at = db.Column(db.DateTime(timezone=True))
