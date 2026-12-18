from app import db
from app.models import User
from app.services.user_service import hash_password

def test_user_forbidden_admin_api(client):
    with client.application.app_context():
        db.session.add(User(username="u",password_hash=hash_password("password123"),role="user")); db.session.commit()
    client.post("/api/login",json={"username":"u","password":"password123"})
    assert client.get("/api/admin/users").status_code==403
