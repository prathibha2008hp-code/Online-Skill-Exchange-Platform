"""Notification HTTP endpoints (`/api/notifications*`)."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_current_user, jwt_required

from app.schemas.notification_schema import parse_unread_filter, serialize_notification
from app.services.exceptions import ForbiddenError, NotFoundError
from app.services.notification_service import (
    delete_notification,
    list_user_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications_bp.get("")
@jwt_required()
def get_notifications():
    """Return notifications for the authenticated user ordered newest first."""
    user = get_current_user()
    raw_unread = request.args.get("unread")
    if raw_unread is None:
        raw_unread = request.args.get("unread_only")

    try:
        unread_only = parse_unread_filter(raw_unread)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    items, unread_count = list_user_notifications(user.id, unread_only=unread_only)
    return (
        jsonify(
            {
                "notifications": [serialize_notification(item) for item in items],
                "unread_count": unread_count,
            }
        ),
        200,
    )


@notifications_bp.patch("/read-all")
@jwt_required()
def read_all_notifications():
    """Mark all unread notifications belonging to the authenticated user as read."""
    user = get_current_user()
    updated_count = mark_all_notifications_read(user.id)
    return (
        jsonify(
            {
                "message": "All notifications marked as read.",
                "updated_count": updated_count,
            }
        ),
        200,
    )


@notifications_bp.patch("/<int:notification_id>/read")
@jwt_required()
def read_notification(notification_id: int):
    """Mark a single notification owned by the authenticated user as read."""
    user = get_current_user()
    try:
        note = mark_notification_read(user.id, notification_id)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ForbiddenError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify({"notification": serialize_notification(note)}), 200


@notifications_bp.delete("/<int:notification_id>")
@jwt_required()
def remove_notification(notification_id: int):
    """Delete a notification owned by the authenticated user."""
    user = get_current_user()
    try:
        delete_notification(user.id, notification_id)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ForbiddenError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify({"message": "Notification deleted."}), 200
