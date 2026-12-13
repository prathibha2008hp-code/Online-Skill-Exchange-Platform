"""SkillSwap Flask application factory."""

import os

from flask import Flask, jsonify

from app.config import config_by_name
from app.extensions import cors, db, jwt, migrate
from app.routes import register_blueprints


def _validate_security_config(app: Flask) -> None:
    """Fail fast if required cryptographic keys are missing."""
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is not configured. Set SECRET_KEY in backend/.env or environment."
        )
    if not app.config.get("JWT_SECRET_KEY"):
        raise RuntimeError(
            "JWT_SECRET_KEY is not configured. Set JWT_SECRET_KEY in backend/.env or environment."
        )


def _register_jwt_callbacks() -> None:
    """Configure JWT blocklist verification, user loading, and JSON error responses."""
    from app.models import TokenBlocklist, User

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload: dict) -> bool:
        jti = jwt_payload.get("jti")
        if not jti:
            return True
        stmt = db.select(TokenBlocklist.id).filter_by(jti=jti)
        return db.session.scalar(stmt) is not None

    @jwt.user_lookup_loader
    def load_authenticated_user(_jwt_header, jwt_data: dict):
        identity = jwt_data.get("sub")
        try:
            user_id = int(identity)
        except (TypeError, ValueError):
            return None
        return db.session.get(User, user_id)

    @jwt.unauthorized_loader
    def handle_missing_token(_reason: str):
        return jsonify({"error": "Authentication is required."}), 401

    @jwt.invalid_token_loader
    def handle_invalid_token(_reason: str):
        return jsonify({"error": "Invalid authentication token."}), 401

    @jwt.expired_token_loader
    def handle_expired_token(_jwt_header, _jwt_payload: dict):
        return jsonify({"error": "Authentication token has expired."}), 401

    @jwt.revoked_token_loader
    def handle_revoked_token(_jwt_header, _jwt_payload: dict):
        return jsonify({"error": "Authentication token has been revoked."}), 401

    @jwt.user_lookup_error_loader
    def handle_missing_user(_jwt_header, _jwt_payload: dict):
        return jsonify({"error": "Authenticated user no longer exists."}), 401


def _register_error_handlers(app: Flask) -> None:
    """Return consistent JSON payloads for common HTTP errors."""

    @app.errorhandler(400)
    def handle_bad_request(_error):
        return jsonify({"error": "Bad request."}), 400

    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(500)
    def handle_internal_error(_error):
        db.session.rollback()
        return jsonify({"error": "An unexpected internal error occurred."}), 500


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure a Flask application instance."""
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    config_class = config_by_name.get(env_name, config_by_name["development"])

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    _validate_security_config(app)

    # Ensure the instance directory exists for SQLite storage.
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    from app import models  # noqa: F401 - register models with SQLAlchemy & Flask-Migrate

    migrate.init_app(app, db, render_as_batch=True)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": app.config.get("CORS_ORIGINS", []),
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
            }
        },
    )
    _register_jwt_callbacks()
    _register_error_handlers(app)
    register_blueprints(app)

    return app
