"""Validation and safe serialization helpers for exchange requests."""

from typing import Any

from app.models import ExchangeRequest, User, VALID_EXCHANGE_STATUSES
from app.schemas.skill_schema import serialize_skill

ALLOWED_PATCH_STATUSES = ("accepted", "rejected", "cancelled")


def _is_positive_int(value: Any) -> bool:
    """Return True if value is a positive integer (excluding booleans)."""
    return not isinstance(value, bool) and isinstance(value, int) and value > 0


def validate_create_request_payload(
    data: Any,
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """Validate payload for creating a skill exchange request."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}

    for field in ("receiver_id", "offered_skill_id", "requested_skill_id"):
        if not _is_positive_int(data.get(field)):
            errors[field] = f"{field} must be a positive integer."

    raw_message = data.get("message")
    if raw_message is None:
        message = ""
    elif not isinstance(raw_message, str):
        errors["message"] = "message must be a string."
        message = ""
    else:
        message = raw_message.strip()
        if len(message) > 1000:
            errors["message"] = "message must be at most 1000 characters."

    if errors:
        return None, errors

    return (
        {
            "receiver_id": data["receiver_id"],
            "offered_skill_id": data["offered_skill_id"],
            "requested_skill_id": data["requested_skill_id"],
            "message": message,
        },
        None,
    )


def validate_update_request_status_payload(
    data: Any,
) -> tuple[str | None, dict[str, str] | None]:
    """Validate payload for updating an exchange request status."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    raw_status = data.get("status")
    if not isinstance(raw_status, str) or not raw_status.strip():
        return None, {"status": "status is required."}

    cleaned = raw_status.strip().lower()
    if cleaned not in ALLOWED_PATCH_STATUSES:
        return None, {
            "status": f"status must be one of: {', '.join(ALLOWED_PATCH_STATUSES)}."
        }

    return cleaned, None


def validate_status_filter(status: str | None) -> str | None:
    """Normalize and validate optional ?status= filter query parameter."""
    if status is None:
        return None
    cleaned = status.strip().lower()
    if not cleaned:
        return None
    if cleaned not in VALID_EXCHANGE_STATUSES:
        raise ValueError(
            f"status filter must be one of: {', '.join(VALID_EXCHANGE_STATUSES)}."
        )
    return cleaned


def serialize_public_user(user: User) -> dict[str, Any]:
    """Serialize non-sensitive public user info (excludes email and password_hash)."""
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
    }


def serialize_exchange_request(req: ExchangeRequest) -> dict[str, Any]:
    """Serialize an ExchangeRequest with safe sender, receiver, and skill data."""
    return {
        "id": req.id,
        "sender_id": req.sender_id,
        "receiver_id": req.receiver_id,
        "offered_skill_id": req.offered_skill_id,
        "requested_skill_id": req.requested_skill_id,
        "message": req.message,
        "status": req.status,
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "sender": serialize_public_user(req.sender),
        "receiver": serialize_public_user(req.receiver),
        "offered_skill": serialize_skill(req.offered_skill),
        "requested_skill": serialize_skill(req.requested_skill),
    }
