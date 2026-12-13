"""Skill exchange request database model."""

from datetime import datetime, timezone

from app.extensions import db

VALID_EXCHANGE_STATUSES = ("pending", "accepted", "rejected", "cancelled")


def _utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class ExchangeRequest(db.Model):
    """Peer-to-peer skill exchange request between two users."""

    __tablename__ = "exchange_requests"
    __table_args__ = (
        db.CheckConstraint(
            "sender_id != receiver_id",
            name="ck_exchange_requests_no_self_request",
        ),
        db.CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected', 'cancelled')",
            name="ck_exchange_requests_valid_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    receiver_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    offered_skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    requested_skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    message = db.Column(db.Text, nullable=False, default="")
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        index=True,
    )

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id],
        back_populates="sent_requests",
    )
    receiver = db.relationship(
        "User",
        foreign_keys=[receiver_id],
        back_populates="received_requests",
    )
    offered_skill = db.relationship("Skill", foreign_keys=[offered_skill_id])
    requested_skill = db.relationship("Skill", foreign_keys=[requested_skill_id])

    def __repr__(self) -> str:
        return (
            f"<ExchangeRequest id={self.id} sender_id={self.sender_id} "
            f"receiver_id={self.receiver_id} status={self.status!r}>"
        )
