"""Skill catalog and user-skill relationship business logic."""

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Skill, UserOfferedSkill, UserWantedSkill
from app.services.exceptions import ConflictError, ForbiddenError, NotFoundError


def list_skills(category: str | None = None, search: str | None = None) -> list[Skill]:
    """List catalog skills with optional category and case-insensitive search filtering."""
    stmt = db.select(Skill)

    if category:
        cleaned_category = category.strip()
        if cleaned_category and cleaned_category.lower() != "all skills":
            stmt = stmt.filter(func.lower(Skill.category) == cleaned_category.lower())

    if search:
        cleaned_search = search.strip()
        if cleaned_search:
            stmt = stmt.filter(Skill.name.ilike(f"%{cleaned_search}%"))

    stmt = stmt.order_by(Skill.name.asc())
    return list(db.session.scalars(stmt).all())


def create_skill(name: str, category: str = "Other") -> Skill:
    """Create a catalog skill while preventing case-insensitive duplicates."""
    cleaned_name = name.strip()
    existing = db.session.scalar(
        db.select(Skill).filter(func.lower(Skill.name) == cleaned_name.lower())
    )
    if existing is not None:
        raise ConflictError("A skill with this name already exists.")

    skill = Skill(name=cleaned_name, category=category)
    db.session.add(skill)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError("A skill with this name already exists.") from exc

    return skill


def _resolve_or_create_skill(
    skill_id: int | None = None,
    name: str | None = None,
    category: str = "Other",
) -> Skill:
    """Fetch a Skill by ID or resolve/create it by case-insensitive name."""
    if skill_id is not None:
        skill = db.session.get(Skill, skill_id)
        if skill is None:
            raise NotFoundError("Skill not found.")
        return skill

    cleaned_name = (name or "").strip()
    existing = db.session.scalar(
        db.select(Skill).filter(func.lower(Skill.name) == cleaned_name.lower())
    )
    if existing is not None:
        if existing.category == "Other" and category != "Other":
            existing.category = category
            db.session.flush()
        return existing

    skill = Skill(name=cleaned_name, category=category)
    db.session.add(skill)
    db.session.flush()
    return skill


def get_user_skills(user_id: int) -> tuple[list[UserOfferedSkill], list[UserWantedSkill]]:
    """Return offered and wanted skill entries for a user."""
    offered = list(
        db.session.scalars(
            db.select(UserOfferedSkill)
            .options(joinedload(UserOfferedSkill.skill))
            .filter_by(user_id=user_id)
            .order_by(UserOfferedSkill.id.asc())
        ).all()
    )
    wanted = list(
        db.session.scalars(
            db.select(UserWantedSkill)
            .options(joinedload(UserWantedSkill.skill))
            .filter_by(user_id=user_id)
            .order_by(UserWantedSkill.id.asc())
        ).all()
    )
    return offered, wanted


def add_offered_skill(
    user_id: int,
    *,
    skill_id: int | None = None,
    name: str | None = None,
    category: str = "Other",
    proficiency_level: str = "Beginner",
) -> UserOfferedSkill:
    """Link an offered skill to a user inside a transaction, rejecting duplicates."""
    try:
        skill = _resolve_or_create_skill(skill_id=skill_id, name=name, category=category)
        existing = db.session.scalar(
            db.select(UserOfferedSkill).filter_by(user_id=user_id, skill_id=skill.id)
        )
        if existing is not None:
            db.session.rollback()
            raise ConflictError("This skill is already in your offered skills.")

        entry = UserOfferedSkill(
            user_id=user_id,
            skill_id=skill.id,
            proficiency_level=proficiency_level,
        )
        db.session.add(entry)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError("This skill is already in your offered skills.") from exc
    except Exception:
        db.session.rollback()
        raise

    return db.session.scalar(
        db.select(UserOfferedSkill)
        .options(joinedload(UserOfferedSkill.skill))
        .filter_by(id=entry.id)
    )


def add_wanted_skill(
    user_id: int,
    *,
    skill_id: int | None = None,
    name: str | None = None,
    category: str = "Other",
) -> UserWantedSkill:
    """Link a wanted skill to a user inside a transaction, rejecting duplicates."""
    try:
        skill = _resolve_or_create_skill(skill_id=skill_id, name=name, category=category)
        existing = db.session.scalar(
            db.select(UserWantedSkill).filter_by(user_id=user_id, skill_id=skill.id)
        )
        if existing is not None:
            db.session.rollback()
            raise ConflictError("This skill is already in your wanted skills.")

        entry = UserWantedSkill(user_id=user_id, skill_id=skill.id)
        db.session.add(entry)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError("This skill is already in your wanted skills.") from exc
    except Exception:
        db.session.rollback()
        raise

    return db.session.scalar(
        db.select(UserWantedSkill)
        .options(joinedload(UserWantedSkill.skill))
        .filter_by(id=entry.id)
    )


def remove_offered_skill(user_id: int, offered_id: int) -> None:
    """Delete an offered skill belonging to the user."""
    entry = db.session.get(UserOfferedSkill, offered_id)
    if entry is None:
        raise NotFoundError("Offered skill not found.")
    if entry.user_id != user_id:
        raise ForbiddenError("You are not authorized to delete this skill.")

    db.session.delete(entry)
    db.session.commit()


def remove_wanted_skill(user_id: int, wanted_id: int) -> None:
    """Delete a wanted skill belonging to the user."""
    entry = db.session.get(UserWantedSkill, wanted_id)
    if entry is None:
        raise NotFoundError("Wanted skill not found.")
    if entry.user_id != user_id:
        raise ForbiddenError("You are not authorized to delete this skill.")

    db.session.delete(entry)
    db.session.commit()
