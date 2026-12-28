import io
import json
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken
from flask import current_app
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload

from .. import db
from ..models import DriveCredential, EvidenceAsset

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _fernet():
    key = current_app.config.get("GOOGLE_TOKEN_ENCRYPTION_KEY", "")
    if not key:
        raise RuntimeError("ยังไม่ได้ตั้งค่า GOOGLE_TOKEN_ENCRYPTION_KEY")
    return Fernet(key.encode("utf-8"))


def _client_config():
    client_id = current_app.config.get("GOOGLE_CLIENT_ID")
    client_secret = current_app.config.get("GOOGLE_CLIENT_SECRET")
    redirect_uri = current_app.config.get("GOOGLE_REDIRECT_URI")
    if not all((client_id, client_secret, redirect_uri)):
        raise RuntimeError("ยังตั้งค่า Google OAuth Client ไม่ครบ")
    return {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri],
        }
    }


def build_oauth_flow(state=None):
    flow = Flow.from_client_config(_client_config(), scopes=SCOPES, state=state)
    flow.redirect_uri = current_app.config["GOOGLE_REDIRECT_URI"]
    return flow


def save_credentials(credentials):
    if not credentials.refresh_token:
        raise RuntimeError("Google ไม่ส่ง Refresh Token กลับมา กรุณาถอนสิทธิ์แอปแล้วเชื่อมต่อใหม่")
    payload = credentials.to_json().encode("utf-8")
    encrypted = _fernet().encrypt(payload).decode("utf-8")
    row = DriveCredential.query.first()
    if row is None:
        row = DriveCredential()
        db.session.add(row)
    row.encrypted_credentials = encrypted
    row.connected_at = datetime.now(timezone.utc)
    db.session.commit()


def _load_credentials():
    row = DriveCredential.query.first()
    if row is None:
        raise RuntimeError("ยังไม่ได้เชื่อมต่อ Google Drive")
    try:
        payload = _fernet().decrypt(row.encrypted_credentials.encode("utf-8"))
        info = json.loads(payload.decode("utf-8"))
    except (InvalidToken, ValueError) as exc:
        raise RuntimeError("ถอดรหัสข้อมูลเชื่อมต่อ Google Drive ไม่สำเร็จ ตรวจสอบ GOOGLE_TOKEN_ENCRYPTION_KEY") from exc
    credentials = Credentials.from_authorized_user_info(info, SCOPES)
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        save_credentials(credentials)
    if not credentials.valid:
        raise RuntimeError("Google Drive Token ใช้งานไม่ได้ กรุณาเชื่อมต่อ Google Drive ใหม่")
    return credentials


def drive_api():
    return build("drive", "v3", credentials=_load_credentials(), cache_discovery=False)


def upload_evidence(image_bytes, detection_id, camera_id, track_id):
    service = drive_api()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_track = str(track_id or "unknown").replace("/", "_")[:40]
    metadata = {
        "name": f"helmet_{camera_id}_{timestamp}_{safe_track}_{detection_id}.jpg",
        "mimeType": "image/jpeg",
        "appProperties": {"helmet_checkpoint": "evidence", "detection_id": str(detection_id)},
    }
    media = MediaIoBaseUpload(io.BytesIO(image_bytes), mimetype="image/jpeg", resumable=False)
    result = service.files().create(body=metadata, media_body=media, fields="id,name,createdTime").execute()
    asset = EvidenceAsset(
        detection_id=detection_id,
        drive_file_id=result["id"],
        drive_file_name=result.get("name"),
        uploaded_at=datetime.now(timezone.utc),
    )
    db.session.add(asset)
    return asset


def download_evidence(detection_id):
    """Download one evidence image from Drive for an authenticated history request."""
    asset = (
        EvidenceAsset.query
        .filter_by(detection_id=detection_id)
        .filter(EvidenceAsset.deleted_at.is_(None))
        .order_by(EvidenceAsset.uploaded_at.desc())
        .first()
    )
    if asset is None:
        return None

    request = drive_api().files().get_media(fileId=asset.drive_file_id)
    output = io.BytesIO()
    downloader = MediaIoBaseDownload(output, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return output.getvalue()


def cleanup_expired_evidence(now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=30)
    assets = EvidenceAsset.query.filter(
        EvidenceAsset.deleted_at.is_(None),
        EvidenceAsset.uploaded_at < cutoff,
    ).all()
    if not assets:
        return {"checked": 0, "deleted": 0, "failed": 0}
    service = drive_api()
    deleted = failed = 0
    for asset in assets:
        try:
            service.files().delete(fileId=asset.drive_file_id).execute()
            asset.deleted_at = now
            deleted += 1
        except Exception:
            current_app.logger.exception("ลบไฟล์หลักฐาน Google Drive ไม่สำเร็จ: %s", asset.drive_file_id)
            failed += 1
    db.session.commit()
    return {"checked": len(assets), "deleted": deleted, "failed": failed}
