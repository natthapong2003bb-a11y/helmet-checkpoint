from dotenv import load_dotenv

load_dotenv()

from pathlib import Path
from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from .config import Config
from .services.logging_service import setup_logging

db = SQLAlchemy()
limiter = Limiter(key_func=get_remote_address, default_limits=[])


def create_app(test_config=None):
    app = Flask(__name__, static_folder="../static", template_folder="../templates")
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATA_DIR"], "db").mkdir(parents=True, exist_ok=True)
    for key in ("EVIDENCE_DIR", "LOG_DIR", "BACKUP_DIR"):
        Path(app.config[key]).mkdir(parents=True, exist_ok=True)

    setup_logging(app.config["LOG_DIR"])
    db.init_app(app)
    limiter.init_app(app)

    from . import models
    from .api.auth import auth_bp
    from .api.dashboard import dashboard_bp
    from .api.cameras import cameras_bp
    from .api.history import history_bp
    from .api.admin import admin_bp
    from .api.events import events_bp
    from .api.agent import agent_bp
    from .api.google_drive import google_drive_bp

    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(dashboard_bp, url_prefix="/api")
    app.register_blueprint(cameras_bp, url_prefix="/api")
    app.register_blueprint(history_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api")
    app.register_blueprint(events_bp, url_prefix="/api")
    app.register_blueprint(agent_bp, url_prefix="/api")
    app.register_blueprint(google_drive_bp, url_prefix="/api")

    @app.get("/")
    def index():
        from flask import render_template
        return render_template("index.html")

    @app.get("/health")
    def health():
        model_path = Path(app.config["MODEL_PATH"])
        return jsonify(
            status="ok",
            service="helmet-checkpoint",
            model_file_present=model_path.is_file(),
            camera_agent_configured=bool(app.config.get("CAMERA_AGENT_TOKEN")),
        )

    @app.before_request
    def csrf_check():
        agent_endpoints = ("agent.heartbeat", "agent.receive_event", "google_drive.cleanup")
        if (
            request.method in ("POST", "PUT", "PATCH", "DELETE")
            and request.endpoint not in ("auth.login", *agent_endpoints)
        ):
            token = session.get("csrf_token")
            supplied = request.headers.get("X-CSRF-Token")
            if not token or supplied != token:
                return jsonify(error="คำขอไม่ผ่านการตรวจสอบความปลอดภัย กรุณาโหลดหน้าเว็บใหม่"), 400

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=()"
        response.headers["Content-Security-Policy"] = "default-src 'self' data: blob:; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'"
        response.headers["Cache-Control"] = "no-store" if request.path.startswith("/api") else "no-cache"
        return response

    with app.app_context():
        db.create_all()
        from .services.user_service import ensure_initial_users
        ensure_initial_users()

    from .services.camera_manager import camera_manager
    camera_manager.load(app)
    return app
