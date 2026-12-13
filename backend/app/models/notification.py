"""Notification database model."""

from datetime import datetime, timezone

from app.extensions import db

VALID_NOTIFICATION_KINDS = ("request", "accepted", "update", "tip")


def _utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class Notification(db.Model):
    """Activity notification delivered to a user."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind = db.Column(
        db.String(30),
        nullable=False,
        default="update",
        server_default="update",
        index=True,
    )
    request_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "exchange_requests.id",
            name="fk_notifications_request_id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        index=True,
    )

    user = db.relationship("User", back_populates="notifications")
    exchange_request = db.relationship("ExchangeRequest", foreign_keys=[request_id])

    def __repr__(self) -> str:
        return (
            f"<Notification id={self.id} user_id={self.user_id} "
            f"kind={self.kind!r} is_read={self.is_read}>"
        )
