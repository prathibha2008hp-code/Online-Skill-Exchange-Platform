"""Authentication business logic: registration, login, and token revocation."""

from datetime import datetime, timezone

from flask import current_app
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import TokenBlocklist, User
from app.services.exceptions import AuthenticationError, ConflictError


def register_user(
    name: str,
    email: str,
    password: str,
    *,
    college: str = "",
    major: str = "",
) -> User:
    """Create a new user with normalized email and securely hashed password."""
    normalized_email = email.strip().lower()
    existing = db.session.scalar(db.select(User).filter_by(email=normalized_email))
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        name=name.strip(),
        email=normalized_email,
        college=college.strip(),
        major=major.strip(),
    )
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError("An account with this email already exists.") from exc

    return user


def authenticate_user(email: str, password: str) -> tuple[User, str, int]:
    """Verify credentials and issue a signed JWT access token."""
    normalized_email = email.strip().lower()
    user = db.session.scalar(db.select(User).filter_by(email=normalized_email))
    if user is None or not user.check_password(password):
        raise AuthenticationError("Invalid email or password.")

    access_token = create_access_token(identity=str(user.id))
    expires_delta = current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
    expires_in = int(expires_delta.total_seconds())
    return user, access_token, expires_in


def revoke_token(jti: str, token_type: str, user_id: int, exp_timestamp: int) -> None:
    """Persist a revoked JWT identifier in the token blocklist table."""
    existing = db.session.scalar(db.select(TokenBlocklist.id).filter_by(jti=jti))
    if existing is not None:
        return

    expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
    entry = TokenBlocklist(
        jti=jti,
        token_type=token_type,
        user_id=user_id,
        expires_at=expires_at,
    )
    db.session.add(entry)
    db.session.commit()
