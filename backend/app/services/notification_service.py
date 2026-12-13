"""Notification business logic and ownership enforcement."""

from sqlalchemy import func

from app.extensions import db
from app.models import Notification
from app.services.exceptions import ForbiddenError, NotFoundError


def create_notification(
    user_id: int,
    message: str,
    *,
    kind: str = "update",
    request_id: int | None = None,
    commit: bool = True,
) -> Notification:
    """Create a notification record, optionally deferring commit to caller's transaction."""
    note = Notification(
        user_id=user_id,
        kind=kind,
        request_id=request_id,
        message=message,
        is_read=False,
    )
    db.session.add(note)
    if commit:
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
    return note


def list_user_notifications(
    user_id: int,
    unread_only: bool = False,
) -> tuple[list[Notification], int]:
    """Return user's notifications ordered newest first along with unread count."""
    stmt = db.select(Notification).filter(Notification.user_id == user_id)
    if unread_only:
        stmt = stmt.filter(Notification.is_read.is_(False))
    stmt = stmt.order_by(Notification.created_at.desc(), Notification.id.desc())

    notifications = list(db.session.scalars(stmt).all())
    unread_count = db.session.scalar(
        db.select(func.count(Notification.id)).filter(
            Notification.user_id == user_id,
            Notification.is_read.is_(False),
        )
    ) or 0
    return notifications, int(unread_count)


def mark_notification_read(user_id: int, notification_id: int) -> Notification:
    """Mark a single notification as read if owned by the authenticated user."""
    note = db.session.get(Notification, notification_id)
    if note is None:
        raise NotFoundError("Notification not found.")
    if note.user_id != user_id:
        raise ForbiddenError("You are not authorized to update this notification.")

    if not note.is_read:
        note.is_read = True
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
    return note


def mark_all_notifications_read(user_id: int) -> int:
    """Mark all unread notifications belonging to the user as read."""
    try:
        updated = (
            db.session.query(Notification)
            .filter(Notification.user_id == user_id, Notification.is_read.is_(False))
            .update({Notification.is_read: True}, synchronize_session=False)
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return int(updated)


def delete_notification(user_id: int, notification_id: int) -> None:
    """Delete a notification if owned by the authenticated user."""
    note = db.session.get(Notification, notification_id)
    if note is None:
        raise NotFoundError("Notification not found.")
    if note.user_id != user_id:
        raise ForbiddenError("You are not authorized to delete this notification.")

    db.session.delete(note)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
