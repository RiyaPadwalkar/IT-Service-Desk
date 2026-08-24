import os
from pathlib import Path

from flask import Flask, jsonify, request, redirect, url_for
from flask_limiter import Limiter
import logging
from flask_limiter.util import get_remote_address
from sqlalchemy import inspect

from config.database import db, init_db
import models  # registers all models

from controller.auth_controller import bp as auth_bp
from controller.ticket_controller import bp as ticket_bp
from controller.admin_controller import bp as admin_bp
from controller.web_controller import bp as web_bp
from controller.frontend_controller import frontend_bp
from utils.security import current_user
from config.logging_config import configure_logging, audit_log


def _ensure_user_approval_status(app):
    """Add the approval-status column to an existing database once.

    db.create_all() does not alter an already-existing table. This small
    compatibility migration lets the upgraded project start safely against
    the Phase 12-24 database without dropping any existing data.
    """
    with app.app_context():
        inspector = inspect(db.engine)
        if "users" not in inspector.get_table_names():
            return
        columns = {column["name"] for column in inspector.get_columns("users")}
        if "approval_status" not in columns:
            db.session.execute(db.text(
                "ALTER TABLE users ADD COLUMN approval_status VARCHAR(20) "
                "NOT NULL DEFAULT 'approved'"
            ))
            db.session.commit()


def create_app():
    app = Flask(__name__)
    configure_logging(app)

    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY", "development-secret-change-me"
    )
    app.config["JWT_SECRET_KEY"] = os.getenv(
        "JWT_SECRET_KEY", app.config["SECRET_KEY"]
    )
    app.config["JWT_ALGORITHM"] = "HS256"
    app.config["JWT_ACCESS_TOKEN_EXPIRES_MINUTES"] = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", 120)
    )
    app.config["JWT_COOKIE_NAME"] = "access_token"
    app.config["JWT_COOKIE_HTTPONLY"] = True
    app.config["JWT_COOKIE_SAMESITE"] = os.getenv("JWT_COOKIE_SAMESITE", "Lax")
    app.config["JWT_COOKIE_SECURE"] = os.getenv(
        "JWT_COOKIE_SECURE", "false").lower() == "true"

    app.config["MAX_CONTENT_LENGTH"] = int(
        os.getenv("MAX_CONTENT_LENGTH", 10 * 1024 * 1024)
    )
    app.config["MAX_FILE_SIZE_BYTES"] = int(
        os.getenv("MAX_FILE_SIZE_BYTES", 5 * 1024 * 1024)
    )

    app.config["UPLOAD_FOLDER"] = os.getenv(
        "UPLOAD_FOLDER",
        str(Path(__file__).resolve().parent / "uploads"),
    )

    init_db(app)
    _ensure_user_approval_status(app)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["200 per day", "50 per hour"],
    )
    limiter.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(ticket_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(web_bp)
    app.register_blueprint(frontend_bp)

    @app.context_processor
    def inject_auth_user():
        return {"auth_user": current_user()}

    @app.before_request
    def log_request_start():
        # Do not log Authorization headers, cookies, passwords, or request bodies.
        if request.path.startswith("/static/"):
            return

        user = current_user()
        user_id = getattr(user, "id", None)
        role = getattr(getattr(user, "role", None), "name", None)

        app.logger.info(
            "REQUEST_START method=%s path=%s user_id=%s role=%s remote_addr=%s",
            request.method,
            request.path,
            user_id if user_id is not None else "-",
            role or "-",
            request.remote_addr or "-",
        )

    @app.after_request
    def log_request_end(response):
        if not request.path.startswith("/static/"):
            user = current_user()
            user_id = getattr(user, "id", None)
            role = getattr(getattr(user, "role", None), "name", None)

            app.logger.info(
                "REQUEST_END method=%s path=%s status=%s user_id=%s role=%s",
                request.method,
                request.path,
                response.status_code,
                user_id if user_id is not None else "-",
                role or "-",
            )

            if response.status_code in (401, 403):
                audit_log(
                    "AUTHORIZATION_EVENT method=%s path=%s status=%s user_id=%s role=%s",
                    logging.WARNING,
                )
        return response

    @app.get("/health")
    def health():
        try:
            db.session.execute(db.text("SELECT 1"))
            return jsonify({
                "status": "healthy",
                "database": "connected",
                "authentication": "jwt",
            }), 200
        except Exception:
            return jsonify({
                "status": "unhealthy",
                "database": "unavailable",
            }), 503

    @app.errorhandler(413)
    def too_large(error):
        app.logger.warning(
            "REQUEST_REJECTED reason=payload_too_large method=%s path=%s remote_addr=%s",
            request.method,
            request.path,
            request.remote_addr or "-",
        )
        if request.path.startswith("/employee/tickets/") and request.path.endswith("/attachments"):
            ticket_id = request.path.split("/")[3]
            return redirect(url_for(
                "frontend.ticket_details",
                ticket_id=int(ticket_id),
                error="File or request too large. Maximum allowed file size is 5 MB.",
                _anchor="attachments",
            ))
        if request.path.startswith("/agent/tickets/") and request.path.endswith("/attachments"):
            ticket_id = request.path.split("/")[3]
            return redirect(url_for(
                "frontend.agent_ticket_details",
                ticket_id=int(ticket_id),
                error="File or request too large. Maximum allowed file size is 5 MB.",
                _anchor="attachments",
            ))
        return jsonify({"error": "File or request too large"}), 413

    @app.errorhandler(404)
    def not_found(error):
        app.logger.warning(
            "REQUEST_REJECTED reason=not_found method=%s path=%s remote_addr=%s",
            request.method,
            request.path,
            request.remote_addr or "-",
        )
        return jsonify({"error": "Endpoint not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.exception(
            "APPLICATION_ERROR method=%s path=%s",
            request.method,
            request.path,
        )
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()


if __name__ == "__main__":
    print("\n========== REGISTERED ROUTES ==========")
    for rule in app.url_map.iter_rules():
        print(rule.methods, "->", rule)
    print("=======================================\n")

    app.run(host="127.0.0.1", port=5000, debug=True)
