"""Tests for SQLAlchemy models, relationships, defaults, and constraints."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    ExchangeRequest,
    Notification,
    Skill,
    User,
    UserOfferedSkill,
    UserWantedSkill,
)


def _make_user(name: str, email: str, password: str = "swap12345", bio: str = "") -> User:
    """Create a User instance with a hashed password."""
    user = User(name=name, email=email, bio=bio)
    user.set_password(password)
    return user


def test_all_tables_registered_in_metadata(app):
    """All core tables should be registered on SQLAlchemy metadata for migrations."""
    expected_tables = {
        "users",
        "skills",
        "user_offered_skills",
        "user_wanted_skills",
        "exchange_requests",
        "notifications",
        "token_blocklist",
    }
    assert expected_tables.issubset(set(db.metadata.tables.keys()))


def test_create_user_defaults_and_password_hashing(db_session):
    """User should hash passwords securely and apply safe defaults."""
    user = _make_user("Maya Patel", "maya@skillswap.demo", password="strongpassword")
    db_session.add(user)
    db_session.commit()

    assert user.id is not None
    assert user.bio == ""
    assert user.created_at is not None
    assert user.password_hash != "strongpassword"
    assert user.check_password("strongpassword") is True
    assert user.check_password("wrongpassword") is False

    with pytest.raises(ValueError):
        user.set_password("")


def test_duplicate_user_email_rejected(db_session):
    """Email uniqueness constraint should prevent duplicate user emails."""
    db_session.add(_make_user("Maya Patel", "maya@skillswap.demo"))
    db_session.commit()

    db_session.add(_make_user("Another Maya", "maya@skillswap.demo"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_skill_defaults_and_unique_name_constraint(db_session):
    """Skill should default category to 'Other' and enforce unique skill names."""
    custom = Skill(name="Chess")
    python_skill = Skill(name="Python", category="Technology")
    db_session.add_all([custom, python_skill])
    db_session.commit()

    assert custom.category == "Other"
    assert python_skill.id is not None

    db_session.add(Skill(name="Python", category="Technology"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_offered_and_wanted_skills_prevent_duplicates(db_session):
    """Users can link offered/wanted skills once per skill with proper relationships."""
    user = _make_user("Leo Kim", "leo@skillswap.demo")
    java = Skill(name="Java", category="Technology")
    figma = Skill(name="Figma", category="Design")
    db_session.add_all([user, java, figma])
    db_session.flush()

    offered = UserOfferedSkill(user_id=user.id, skill_id=java.id, proficiency_level="Advanced")
    wanted = UserWantedSkill(user_id=user.id, skill_id=figma.id)
    db_session.add_all([offered, wanted])
    db_session.commit()

    assert offered.proficiency_level == "Advanced"
    assert user.offered_skills == [offered]
    assert user.wanted_skills == [wanted]
    assert java.offered_by == [offered]
    assert figma.wanted_by == [wanted]

    # Duplicate offered skill for the same user should fail
    db_session.add(UserOfferedSkill(user_id=user.id, skill_id=java.id))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Duplicate wanted skill for the same user should fail
    db_session.add(UserWantedSkill(user_id=user.id, skill_id=figma.id))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_exchange_request_creation_and_relationships(db_session):
    """ExchangeRequest should link sender, receiver, skills, and safe defaults."""
    maya = _make_user("Maya Patel", "maya@skillswap.demo")
    leo = _make_user("Leo Kim", "leo@skillswap.demo")
    python_skill = Skill(name="Python", category="Technology")
    java_skill = Skill(name="Java", category="Technology")
    db_session.add_all([maya, leo, python_skill, java_skill])
    db_session.flush()

    req = ExchangeRequest(
        sender_id=leo.id,
        receiver_id=maya.id,
        offered_skill_id=java_skill.id,
        requested_skill_id=python_skill.id,
    )
    db_session.add(req)
    db_session.commit()

    assert req.status == "pending"
    assert req.message == ""
    assert req.created_at is not None
    assert req.sender == leo
    assert req.receiver == maya
    assert req.offered_skill == java_skill
    assert req.requested_skill == python_skill
    assert leo.sent_requests == [req]
    assert maya.received_requests == [req]


def test_exchange_request_prevents_self_request_and_invalid_status(db_session):
    """Check constraints should reject self-requests and invalid statuses."""
    maya = _make_user("Maya Patel", "maya@skillswap.demo")
    leo = _make_user("Leo Kim", "leo@skillswap.demo")
    python_skill = Skill(name="Python", category="Technology")
    java_skill = Skill(name="Java", category="Technology")
    db_session.add_all([maya, leo, python_skill, java_skill])
    db_session.flush()

    self_req = ExchangeRequest(
        sender_id=maya.id,
        receiver_id=maya.id,
        offered_skill_id=python_skill.id,
        requested_skill_id=java_skill.id,
    )
    db_session.add(self_req)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    bad_status_req = ExchangeRequest(
        sender_id=maya.id,
        receiver_id=leo.id,
        offered_skill_id=python_skill.id,
        requested_skill_id=java_skill.id,
        status="invalid_status",
    )
    db_session.add(bad_status_req)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_notification_defaults_and_foreign_key_enforcement(db_session):
    """Notification should default is_read to False and enforce user FK."""
    maya = _make_user("Maya Patel", "maya@skillswap.demo")
    db_session.add(maya)
    db_session.flush()

    note = Notification(user_id=maya.id, message="Welcome to SkillSwap!")
    db_session.add(note)
    db_session.commit()

    assert note.is_read is False
    assert note.created_at is not None
    assert maya.notifications == [note]

    # Non-existent user_id should fail because SQLite FK enforcement is enabled
    orphan = Notification(user_id=999999, message="Orphan notification")
    db_session.add(orphan)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_deleting_user_cascades_related_records(db_session):
    """Deleting a user should cascade-delete their skills, requests, and notifications."""
    maya = _make_user("Maya Patel", "maya@skillswap.demo")
    leo = _make_user("Leo Kim", "leo@skillswap.demo")
    python_skill = Skill(name="Python", category="Technology")
    java_skill = Skill(name="Java", category="Technology")
    db_session.add_all([maya, leo, python_skill, java_skill])
    db_session.flush()

    db_session.add(UserOfferedSkill(user_id=maya.id, skill_id=python_skill.id))
    db_session.add(UserWantedSkill(user_id=maya.id, skill_id=java_skill.id))
    db_session.add(Notification(user_id=maya.id, message="Hello Maya"))
    db_session.add(
        ExchangeRequest(
            sender_id=maya.id,
            receiver_id=leo.id,
            offered_skill_id=python_skill.id,
            requested_skill_id=java_skill.id,
        )
    )
    db_session.commit()

    db_session.delete(maya)
    db_session.commit()

    assert db_session.query(UserOfferedSkill).count() == 0
    assert db_session.query(UserWantedSkill).count() == 0
    assert db_session.query(Notification).count() == 0
    assert db_session.query(ExchangeRequest).count() == 0
