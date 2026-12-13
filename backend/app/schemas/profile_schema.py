"""Validation and serialization helpers for user profile endpoints."""

from typing import Any
from urllib.parse import urlparse

from app.models import User
from app.schemas.auth_schema import serialize_user
from app.schemas.skill_schema import serialize_offered_skill, serialize_wanted_skill

VALID_AVAILABILITIES = (
    "Flexible",
    "Weekday mornings",
    "Weekday afternoons",
    "Weekday evenings",
    "Weekends",
)
VALID_AVATAR_COLORS = ("lavender", "mint", "rose", "sky", "blue", "peach", "gold")
ALLOWED_PROFILE_FIELDS = {
    "name",
    "bio",
    "college",
    "major",
    "location",
    "availability",
    "avatar_color",
    "photo_url",
}
PROTECTED_FIELDS = {"id", "user_id", "email", "password", "password_hash", "created_at"}


def validate_profile_update_payload(
    data: Any,
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """Validate fields for updating the authenticated user's own profile."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    for key in data:
        if key in PROTECTED_FIELDS:
            errors[key] = f"{key} cannot be modified."
        elif key not in ALLOWED_PROFILE_FIELDS:
            errors[key] = f"{key} is not a recognized profile field."

    if errors:
        return None, errors

    updates: dict[str, Any] = {}

    if "name" in data:
        raw = data["name"]
        if not isinstance(raw, str) or len(raw.strip()) < 2:
            errors["name"] = "Name must be at least 2 characters."
        elif len(raw.strip()) > 120:
            errors["name"] = "Name must be at most 120 characters."
        else:
            updates["name"] = raw.strip()

    for field, max_len in (("bio", 280), ("college", 150), ("major", 120), ("location", 120)):
        if field in data:
            raw = data[field]
            if not isinstance(raw, str):
                errors[field] = f"{field} must be a string."
            elif len(raw.strip()) > max_len:
                errors[field] = f"{field} must be at most {max_len} characters."
            else:
                updates[field] = raw.strip()

    if "availability" in data:
        raw = data["availability"]
        if not isinstance(raw, str) or raw.strip() not in VALID_AVAILABILITIES:
            errors["availability"] = (
                f"Availability must be one of: {', '.join(VALID_AVAILABILITIES)}."
            )
        else:
            updates["availability"] = raw.strip()

    if "avatar_color" in data:
        raw = data["avatar_color"]
        if not isinstance(raw, str) or raw.strip().lower() not in VALID_AVATAR_COLORS:
            errors["avatar_color"] = (
                f"Avatar color must be one of: {', '.join(VALID_AVATAR_COLORS)}."
            )
        else:
            updates["avatar_color"] = raw.strip().lower()

    if "photo_url" in data:
        raw = data["photo_url"]
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            updates["photo_url"] = None
        elif not isinstance(raw, str):
            errors["photo_url"] = "photo_url must be a string or null."
        else:
            cleaned_url = raw.strip()
            parsed = urlparse(cleaned_url)
            if len(cleaned_url) > 500 or parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors["photo_url"] = "photo_url must be a valid http(s) URL up to 500 characters."
            else:
                updates["photo_url"] = cleaned_url

    if not errors and not updates:
        errors["_form"] = "Provide at least one profile field to update."

    if errors:
        return None, errors

    return updates, None


def serialize_profile(user: User) -> dict[str, Any]:
    """Serialize full safe profile including offered and wanted skills."""
    data = serialize_user(user)
    data["offered_skills"] = [serialize_offered_skill(item) for item in user.offered_skills]
    data["wanted_skills"] = [serialize_wanted_skill(item) for item in user.wanted_skills]
    return data


def serialize_public_profile(user: User) -> dict[str, Any]:
    """Serialize non-sensitive public profile for peer discovery (no email or password_hash)."""
    return {
        "id": user.id,
        "name": user.name,
        "bio": user.bio,
        "college": user.college,
        "major": user.major,
        "location": user.location,
        "availability": user.availability,
        "avatar_color": user.avatar_color,
        "photo_url": user.photo_url,
        "offered_skills": [serialize_offered_skill(item) for item in user.offered_skills],
        "wanted_skills": [serialize_wanted_skill(item) for item in user.wanted_skills],
    }
