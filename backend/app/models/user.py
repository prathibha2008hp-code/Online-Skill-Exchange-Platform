"""User database model."""

from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def _utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class User(db.Model):
    """Registered student account in SkillSwap."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.Text, nullable=False, default="", server_default="")
    college = db.Column(db.String(150), nullable=False, default="", server_default="")
    major = db.Column(db.String(120), nullable=False, default="", server_default="")
    location = db.Column(db.String(120), nullable=False, default="", server_default="")
    availability = db.Column(
        db.String(50),
        nullable=False,
        default="Flexible",
        server_default="Flexible",
    )
    avatar_color = db.Column(
        db.String(30),
        nullable=False,
        default="lavender",
        server_default="lavender",
    )
    photo_url = db.Column(db.String(500), nullable=True, default=None)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)

    offered_skills = db.relationship(
        "UserOfferedSkill",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    wanted_skills = db.relationship(
        "UserWantedSkill",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    sent_requests = db.relationship(
        "ExchangeRequest",
        foreign_keys="ExchangeRequest.sender_id",
        back_populates="sender",
        cascade="all, delete-orphan",
    )
    received_requests = db.relationship(
        "ExchangeRequest",
        foreign_keys="ExchangeRequest.receiver_id",
        back_populates="receiver",
        cascade="all, delete-orphan",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def set_password(self, password: str) -> None:
        """Hash and store a plaintext password securely."""
        if not password:
            raise ValueError("Password must not be empty.")
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"
