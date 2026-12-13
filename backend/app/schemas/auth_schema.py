"""Input validation and safe serialization helpers for authentication."""

import re
from typing import Any

from app.models import User

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _clean_str(value: Any) -> str:
    """Safely convert string inputs to stripped text, returning '' for non-strings."""
    if not isinstance(value, str):
        return ""
    return value.strip()


def validate_register_payload(data: Any) -> tuple[dict[str, str] | None, dict[str, str] | None]:
    """Validate and normalize registration payload (`name`, `email`, `password`)."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    name = _clean_str(data.get("name"))
    email = _clean_str(data.get("email")).lower()
    raw_password = data.get("password")

    if len(name) < 2:
        errors["name"] = "Name must be at least 2 characters."
    elif len(name) > 120:
        errors["name"] = "Name must be at most 120 characters."

    if not email or not _EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address."
    elif len(email) > 255:
        errors["email"] = "Email must be at most 255 characters."

    if not isinstance(raw_password, str) or not raw_password.strip():
        errors["password"] = "Password is required."
    elif len(raw_password) < 8:
        errors["password"] = "Password must be at least 8 characters."
    elif len(raw_password) > 128:
        errors["password"] = "Password must be at most 128 characters."

    college = _clean_str(data.get("college"))
    major = _clean_str(data.get("major"))

    if len(college) > 150:
        errors["college"] = "College must be at most 150 characters."
    if len(major) > 120:
        errors["major"] = "Major must be at most 120 characters."

    if errors:
        return None, errors

    return {
        "name": name,
        "email": email,
        "password": raw_password,
        "college": college,
        "major": major,
    }, None


def validate_login_payload(data: Any) -> tuple[dict[str, str] | None, dict[str, str] | None]:
    """Validate and normalize login payload (`email`, `password`)."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    email = _clean_str(data.get("email")).lower()
    raw_password = data.get("password")

    if not email or not _EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address."

    if not isinstance(raw_password, str) or not raw_password:
        errors["password"] = "Password is required."

    if errors:
        return None, errors

    return {"email": email, "password": raw_password}, None


def serialize_user(user: User) -> dict[str, Any]:
    """Serialize safe user fields without ever exposing password_hash."""
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "bio": user.bio,
        "college": user.college,
        "major": user.major,
        "location": user.location,
        "availability": user.availability,
        "avatar_color": user.avatar_color,
        "photo_url": user.photo_url,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
