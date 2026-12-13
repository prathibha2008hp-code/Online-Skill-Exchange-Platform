"""User profile and personal skills HTTP endpoints (`/api/users/me*`)."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_current_user, get_jwt_identity, jwt_required

from app.schemas.profile_schema import (
    serialize_profile,
    serialize_public_profile,
    validate_profile_update_payload,
)
from app.schemas.skill_schema import (
    serialize_offered_skill,
    serialize_wanted_skill,
    validate_add_offered_skill_payload,
    validate_add_wanted_skill_payload,
)
from app.services.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.services.skill_service import (
    add_offered_skill,
    add_wanted_skill,
    get_user_skills,
    remove_offered_skill,
    remove_wanted_skill,
)
from app.services.user_service import (
    get_public_user_by_id,
    list_public_users,
    update_user_profile,
)

users_bp = Blueprint("users", __name__, url_prefix="/api/users")


@users_bp.get("")
@jwt_required(optional=True)
def get_users():
    """List students for peer discovery with optional category and search filters."""
    raw_identity = get_jwt_identity()
    exclude_user_id = int(raw_identity) if raw_identity is not None else None
    category = request.args.get("category")
    search = request.args.get("search") or request.args.get("q")
    peers = list_public_users(
        exclude_user_id=exclude_user_id,
        category=category,
        search=search,
    )
    return jsonify({"users": [serialize_public_profile(peer) for peer in peers]}), 200


@users_bp.get("/<int:user_id>")
def get_user_profile(user_id: int):
    """Return a student's safe public profile."""
    try:
        peer = get_public_user_by_id(user_id)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    return jsonify({"user": serialize_public_profile(peer)}), 200


@users_bp.get("/me")
@jwt_required()
def get_my_profile():
    """Return the authenticated user's safe profile."""
    user = get_current_user()
    return jsonify({"user": serialize_profile(user)}), 200


@users_bp.put("/me")
@jwt_required()
def update_my_profile():
    """Update allowed profile fields for the authenticated user only."""
    user = get_current_user()
    payload = request.get_json(silent=True)
    updates, errors = validate_profile_update_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    updated_user = update_user_profile(user, updates)
    return (
        jsonify(
            {
                "message": "Profile updated successfully.",
                "user": serialize_profile(updated_user),
            }
        ),
        200,
    )


@users_bp.get("/me/skills")
@jwt_required()
def list_my_skills():
    """Return offered and wanted skills for the authenticated user."""
    user = get_current_user()
    offered, wanted = get_user_skills(user.id)
    return (
        jsonify(
            {
                "offered": [serialize_offered_skill(item) for item in offered],
                "wanted": [serialize_wanted_skill(item) for item in wanted],
            }
        ),
        200,
    )


@users_bp.post("/me/skills/offered")
@jwt_required()
def add_my_offered_skill():
    """Add an offered skill and proficiency level for the authenticated user."""
    user = get_current_user()
    payload = request.get_json(silent=True)
    cleaned, errors = validate_add_offered_skill_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        entry = add_offered_skill(
            user.id,
            skill_id=cleaned["skill_id"],
            name=cleaned["name"],
            category=cleaned["category"],
            proficiency_level=cleaned["proficiency_level"],
        )
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": "Offered skill added.",
                "offered_skill": serialize_offered_skill(entry),
            }
        ),
        201,
    )


@users_bp.post("/me/skills/wanted")
@jwt_required()
def add_my_wanted_skill():
    """Add a wanted skill for the authenticated user."""
    user = get_current_user()
    payload = request.get_json(silent=True)
    cleaned, errors = validate_add_wanted_skill_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        entry = add_wanted_skill(
            user.id,
            skill_id=cleaned["skill_id"],
            name=cleaned["name"],
            category=cleaned["category"],
        )
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": "Wanted skill added.",
                "wanted_skill": serialize_wanted_skill(entry),
            }
        ),
        201,
    )


@users_bp.delete("/me/skills/offered/<int:offered_id>")
@jwt_required()
def delete_my_offered_skill(offered_id: int):
    """Remove an offered skill owned by the authenticated user."""
    user = get_current_user()
    try:
        remove_offered_skill(user.id, offered_id)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ForbiddenError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify({"message": "Offered skill removed."}), 200


@users_bp.delete("/me/skills/wanted/<int:wanted_id>")
@jwt_required()
def delete_my_wanted_skill(wanted_id: int):
    """Remove a wanted skill owned by the authenticated user."""
    user = get_current_user()
    try:
        remove_wanted_skill(user.id, wanted_id)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ForbiddenError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify({"message": "Wanted skill removed."}), 200
