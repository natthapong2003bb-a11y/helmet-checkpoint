from app import db
from app.models import User
from app.services.user_service import hash_password

def test_login_and_me(client):
    with client.application.app_context():
        db.session.add(User(username="admin",password_hash=hash_password("password123"),role="admin")); db.session.commit()
    r=client.post("/api/login",json={"username":"admin","password":"password123"})
    assert r.status_code==200
    assert client.get("/api/me").json["authenticated"] is True

def test_three_failed_attempts_lock(client):
    with client.application.app_context():
        db.session.add(User(username="u",password_hash=hash_password("correct123"),role="user")); db.session.commit()
    for _ in range(3): client.post("/api/login",json={"username":"u","password":"wrong"})
    r=client.post("/api/login",json={"username":"u","password":"correct123"})
    assert r.status_code==423
