"""Skill catalog HTTP endpoints (`/api/skills`)."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.schemas.skill_schema import serialize_skill, validate_create_skill_payload
from app.services.exceptions import ConflictError
from app.services.skill_service import create_skill, list_skills

skills_bp = Blueprint("skills", __name__, url_prefix="/api/skills")


@skills_bp.get("")
def get_skills():
    """Return available catalog skills with optional category and search filters."""
    category = request.args.get("category")
    search = request.args.get("search") or request.args.get("q")
    skills = list_skills(category=category, search=search)
    return jsonify({"skills": [serialize_skill(skill) for skill in skills]}), 200


@skills_bp.post("")
@jwt_required()
def post_skill():
    """Create a new skill in the catalog while preventing duplicates."""
    payload = request.get_json(silent=True)
    cleaned, errors = validate_create_skill_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        skill = create_skill(name=cleaned["name"], category=cleaned["category"])
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": "Skill created successfully.",
                "skill": serialize_skill(skill),
            }
        ),
        201,
    )
