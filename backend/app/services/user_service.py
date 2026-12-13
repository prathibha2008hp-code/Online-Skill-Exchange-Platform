"""User profile, peer discovery, and dashboard aggregation business logic."""

from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import joinedload, selectinload

from app.extensions import db
from app.models import ExchangeRequest, Notification, User, UserOfferedSkill, UserWantedSkill
from app.services.exceptions import NotFoundError


def update_user_profile(user: User, updates: dict[str, Any]) -> User:
    """Apply validated field updates to the authenticated user inside a transaction."""
    for field, value in updates.items():
        setattr(user, field, value)

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return user


def _public_users_query():
    """Select users with preloaded offered and wanted skills."""
    return db.select(User).options(
        selectinload(User.offered_skills).joinedload(UserOfferedSkill.skill),
        selectinload(User.wanted_skills).joinedload(UserWantedSkill.skill),
    )


def list_public_users(
    *,
    exclude_user_id: int | None = None,
    category: str | None = None,
    search: str | None = None,
) -> list[User]:
    """List students with optional exclusion, category filter, and keyword search."""
    stmt = _public_users_query().order_by(User.id.asc())
    if exclude_user_id is not None:
        stmt = stmt.filter(User.id != exclude_user_id)

    users = list(db.session.scalars(stmt).all())

    cleaned_category = (category or "").strip()
    if cleaned_category and cleaned_category.lower() != "all skills":
        users = [
            user
            for user in users
            if any(
                item.skill.category.lower() == cleaned_category.lower()
                for item in user.offered_skills
            )
        ]

    cleaned_search = (search or "").strip().lower()
    if cleaned_search:
        filtered: list[User] = []
        for user in users:
            offered_text = " ".join(
                f"{item.skill.name} {item.skill.category} {item.proficiency_level}"
                for item in user.offered_skills
            )
            wanted_text = " ".join(item.skill.name for item in user.wanted_skills)
            searchable = (
                f"{user.name} {user.college} {user.major} {user.bio} "
                f"{offered_text} {wanted_text}"
            ).lower()
            if cleaned_search in searchable:
                filtered.append(user)
        users = filtered

    return users


def get_public_user_by_id(user_id: int) -> User:
    """Retrieve a single student's public profile and skills."""
    user = db.session.scalar(_public_users_query().filter(User.id == user_id))
    if user is None:
        raise NotFoundError("Student profile not found.")
    return user


def compute_match_score(viewer: User, peer: User) -> int:
    """Calculate skill compatibility percentage (72-99) matching frontend logic."""
    peer_offers = {item.skill.name.lower() for item in peer.offered_skills}
    viewer_wanted = {item.skill.name.lower() for item in viewer.wanted_skills}
    peer_wanted = {item.skill.name.lower() for item in peer.wanted_skills}
    viewer_offers = {item.skill.name.lower() for item in viewer.offered_skills}

    common = len(peer_offers & viewer_wanted) + len(peer_wanted & viewer_offers)
    return min(99, 72 + common * 12)


def get_dashboard_summary(user: User) -> dict[str, Any]:
    """Assemble dashboard metrics, recommendations, activity, and pending requests."""
    incoming_pending_count = (
        db.session.scalar(
            db.select(func.count(ExchangeRequest.id)).filter(
                ExchangeRequest.receiver_id == user.id,
                ExchangeRequest.status == "pending",
            )
        )
        or 0
    )
    active_exchanges_count = (
        db.session.scalar(
            db.select(func.count(ExchangeRequest.id)).filter(
                ((ExchangeRequest.sender_id == user.id) | (ExchangeRequest.receiver_id == user.id)),
                ExchangeRequest.status == "accepted",
            )
        )
        or 0
    )
    unread_notifications_count = (
        db.session.scalar(
            db.select(func.count(Notification.id)).filter(
                Notification.user_id == user.id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )

    profile_score = min(
        100,
        25
        + (25 if user.bio else 0)
        + (25 if user.offered_skills else 0)
        + (15 if user.wanted_skills else 0)
        + (10 if user.photo_url else 0),
    )

    recent_activity = list(
        db.session.scalars(
            db.select(Notification)
            .filter(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(3)
        ).all()
    )

    peers = list_public_users(exclude_user_id=user.id)
    scored_peers = sorted(
        ((peer, compute_match_score(user, peer)) for peer in peers),
        key=lambda pair: (-pair[1], pair[0].id),
    )[:3]

    incoming_requests = list(
        db.session.scalars(
            db.select(ExchangeRequest)
            .options(
                joinedload(ExchangeRequest.sender),
                joinedload(ExchangeRequest.receiver),
                joinedload(ExchangeRequest.offered_skill),
                joinedload(ExchangeRequest.requested_skill),
            )
            .filter(
                ExchangeRequest.receiver_id == user.id,
                ExchangeRequest.status == "pending",
            )
            .order_by(ExchangeRequest.created_at.desc(), ExchangeRequest.id.desc())
            .limit(2)
        ).all()
    )

    return {
        "stats": {
            "offered_count": len(user.offered_skills),
            "wanted_count": len(user.wanted_skills),
            "incoming_pending_count": int(incoming_pending_count),
            "active_exchanges_count": int(active_exchanges_count),
            "unread_notifications_count": int(unread_notifications_count),
            "profile_score": profile_score,
        },
        "recent_activity": recent_activity,
        "recommended_users": scored_peers,
        "incoming_requests": incoming_requests,
    }
