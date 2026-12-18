import os, bcrypt
from .audit_service import audit
from .. import db
from ..models import User

def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password, hashed):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False

def ensure_initial_users():
    for key, role in (("ADMIN", "admin"), ("USER", "user")):
        username = os.getenv(f"{key}_USERNAME")
        password = os.getenv(f"{key}_PASSWORD")
        if not username or not password or password.startswith("เปลี่ยน"):
            continue
        user = User.query.filter_by(role=role).first()
        if not user:
            db.session.add(User(username=username, password_hash=hash_password(password), role=role))
    db.session.commit()
