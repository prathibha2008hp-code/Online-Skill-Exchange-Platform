"""Validation and serialization helpers for notification endpoints."""

from typing import Any

from app.models import Notification


def parse_unread_filter(raw: str | None) -> bool:
    """Parse an optional boolean query parameter (`true`/`false`/`1`/`0`)."""
    if raw is None or not raw.strip():
        return False
    normalized = raw.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError("unread filter must be a boolean ('true' or 'false').")


def serialize_notification(note: Notification) -> dict[str, Any]:
    """Serialize a Notification record for API responses."""
    return {
        "id": note.id,
        "user_id": note.user_id,
        "kind": note.kind,
        "request_id": note.request_id,
        "message": note.message,
        "is_read": note.is_read,
        "created_at": note.created_at.isoformat() if note.created_at else None,
    }
