"""Skill catalog database model."""

from app.extensions import db


class Skill(db.Model):
    """Canonical skill entry that users can teach or learn."""

    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, default="Other", index=True)

    offered_by = db.relationship(
        "UserOfferedSkill",
        back_populates="skill",
        cascade="all, delete-orphan",
    )
    wanted_by = db.relationship(
        "UserWantedSkill",
        back_populates="skill",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Skill id={self.id} name={self.name!r} category={self.category!r}>"
