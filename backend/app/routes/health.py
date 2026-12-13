"""Health check routes for verifying backend availability."""

from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health_check():
    """Return service health status."""
    return jsonify({"status": "ok", "message": "SkillSwap backend is running"}), 200
