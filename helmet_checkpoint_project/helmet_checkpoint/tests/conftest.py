import pytest
from app import create_app, db
@pytest.fixture
def client(tmp_path):
    app=create_app({"TESTING":True,"SECRET_KEY":"test","SQLALCHEMY_DATABASE_URI":"sqlite:///"+str(tmp_path/"test.db"),"EVIDENCE_DIR":str(tmp_path/"evidence"),"LOG_DIR":str(tmp_path/"logs"),"BACKUP_DIR":str(tmp_path/"backups")})
    with app.test_client() as c:
        with app.app_context(): db.create_all()
        yield c
