"""Authentication HTTP endpoints (`/api/auth/*`)."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_current_user, get_jwt, get_jwt_identity, jwt_required

from app.schemas.auth_schema import (
    serialize_user,
    validate_login_payload,
    validate_register_payload,
)
from app.services.auth_service import (
    AuthenticationError,
    ConflictError,
    authenticate_user,
    register_user,
    revoke_token,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    """Register a new user account and return safe profile data."""
    payload = request.get_json(silent=True)
    cleaned, errors = validate_register_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        user = register_user(
            name=cleaned["name"],
            email=cleaned["email"],
            password=cleaned["password"],
            college=cleaned.get("college", ""),
            major=cleaned.get("major", ""),
        )
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": "User registered successfully.",
                "user": serialize_user(user),
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    """Authenticate credentials and return a JWT access token."""
    payload = request.get_json(silent=True)
    cleaned, errors = validate_login_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        user, access_token, expires_in = authenticate_user(
            email=cleaned["email"],
            password=cleaned["password"],
        )
    except AuthenticationError as exc:
        return jsonify({"error": str(exc)}), 401

    return (
        jsonify(
            {
                "access_token": access_token,
                "token_type": "Bearer",
                "expires_in": expires_in,
                "user": serialize_user(user),
            }
        ),
        200,
    )


@auth_bp.get("/me")
@jwt_required()
def me():
    """Return the currently authenticated user's safe profile."""
    user = get_current_user()
    return jsonify({"user": serialize_user(user)}), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    """Revoke the current authentication token so it can no longer be used."""
    jwt_payload = get_jwt()
    user_id = int(get_jwt_identity())
    revoke_token(
        jti=jwt_payload["jti"],
        token_type=jwt_payload.get("type", "access"),
        user_id=user_id,
        exp_timestamp=int(jwt_payload["exp"]),
    )
    return jsonify({"message": "Successfully logged out."}), 200
