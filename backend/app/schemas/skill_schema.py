"""Validation and serialization helpers for user skills and the skill catalog."""

from typing import Any

from app.models import Skill, UserOfferedSkill, UserWantedSkill

VALID_SKILL_CATEGORIES = (
    "Technology",
    "Design",
    "Languages",
    "Business",
    "Creative",
    "Other",
)
VALID_PROFICIENCY_LEVELS = ("Beginner", "Intermediate", "Advanced", "Native")


def _clean_str(value: Any) -> str:
    """Safely strip string input, returning '' for non-strings."""
    return value.strip() if isinstance(value, str) else ""


def _resolve_case_insensitive_match(value: str, allowed: tuple[str, ...]) -> str | None:
    """Match an input string against allowed values case-insensitively."""
    lookup = {item.lower(): item for item in allowed}
    return lookup.get(value.lower())


def validate_create_skill_payload(data: Any) -> tuple[dict[str, str] | None, dict[str, str] | None]:
    """Validate skill creation payload (`name`, optional `category`)."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    name = _clean_str(data.get("name"))
    raw_category = data.get("category")

    if not name:
        errors["name"] = "Skill name is required."
    elif len(name) > 100:
        errors["name"] = "Skill name must be at most 100 characters."

    if raw_category is None or (isinstance(raw_category, str) and not raw_category.strip()):
        category = "Other"
    elif isinstance(raw_category, str):
        matched = _resolve_case_insensitive_match(raw_category.strip(), VALID_SKILL_CATEGORIES)
        if matched is None:
            errors["category"] = (
                f"Category must be one of: {', '.join(VALID_SKILL_CATEGORIES)}."
            )
            category = ""
        else:
            category = matched
    else:
        errors["category"] = "Category must be a string."
        category = ""

    if errors:
        return None, errors

    return {"name": name, "category": category}, None


def _validate_skill_reference(data: dict[str, Any], errors: dict[str, str]) -> dict[str, Any]:
    """Validate either `skill_id` or `name` (+ optional `category`) in a user-skill payload."""
    has_skill_id = "skill_id" in data and data.get("skill_id") is not None
    has_name = "name" in data and data.get("name") is not None

    if not has_skill_id and not has_name:
        errors["skill_id"] = "Provide either skill_id or skill name."
        return {}

    if has_skill_id:
        skill_id = data.get("skill_id")
        if isinstance(skill_id, bool) or not isinstance(skill_id, int) or skill_id <= 0:
            errors["skill_id"] = "skill_id must be a positive integer."
            return {}
        return {"skill_id": skill_id, "name": None, "category": "Other"}

    cleaned, ref_errors = validate_create_skill_payload(
        {"name": data.get("name"), "category": data.get("category")}
    )
    if ref_errors:
        errors.update(ref_errors)
        return {}
    return {"skill_id": None, "name": cleaned["name"], "category": cleaned["category"]}


def validate_add_offered_skill_payload(
    data: Any,
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """Validate payload for adding an offered skill with proficiency level."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    ref = _validate_skill_reference(data, errors)

    raw_level = data.get("proficiency_level")
    if raw_level is None or (isinstance(raw_level, str) and not raw_level.strip()):
        proficiency_level = "Beginner"
    elif isinstance(raw_level, str):
        matched = _resolve_case_insensitive_match(raw_level.strip(), VALID_PROFICIENCY_LEVELS)
        if matched is None:
            errors["proficiency_level"] = (
                f"Proficiency level must be one of: {', '.join(VALID_PROFICIENCY_LEVELS)}."
            )
            proficiency_level = ""
        else:
            proficiency_level = matched
    else:
        errors["proficiency_level"] = "Proficiency level must be a string."
        proficiency_level = ""

    if errors:
        return None, errors

    return {**ref, "proficiency_level": proficiency_level}, None


def validate_add_wanted_skill_payload(
    data: Any,
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """Validate payload for adding a wanted skill."""
    if not isinstance(data, dict):
        return None, {"_form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    ref = _validate_skill_reference(data, errors)
    if errors:
        return None, errors
    return ref, None


def serialize_skill(skill: Skill) -> dict[str, Any]:
    """Serialize a catalog Skill record."""
    return {
        "id": skill.id,
        "name": skill.name,
        "category": skill.category,
    }


def serialize_offered_skill(entry: UserOfferedSkill) -> dict[str, Any]:
    """Serialize a UserOfferedSkill relationship with skill details."""
    return {
        "id": entry.id,
        "skill_id": entry.skill_id,
        "name": entry.skill.name,
        "category": entry.skill.category,
        "proficiency_level": entry.proficiency_level,
    }


def serialize_wanted_skill(entry: UserWantedSkill) -> dict[str, Any]:
    """Serialize a UserWantedSkill relationship with skill details."""
    return {
        "id": entry.id,
        "skill_id": entry.skill_id,
        "name": entry.skill.name,
        "category": entry.skill.category,
    }
