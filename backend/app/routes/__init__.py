"""Route blueprints package and centralized blueprint registration."""

from flask import Flask

from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.health import health_bp
from app.routes.notifications import notifications_bp
from app.routes.requests import requests_bp
from app.routes.skills import skills_bp
from app.routes.users import users_bp


def register_blueprints(app: Flask) -> None:
    """Attach all API blueprints to the Flask application."""
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(skills_bp)
    app.register_blueprint(requests_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(dashboard_bp)
