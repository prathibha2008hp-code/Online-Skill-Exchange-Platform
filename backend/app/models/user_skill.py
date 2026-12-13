"""Association models linking users with offered and wanted skills."""

from app.extensions import db


class UserOfferedSkill(db.Model):
    """Skill a user can teach, along with their proficiency level."""

    __tablename__ = "user_offered_skills"
    __table_args__ = (
        db.UniqueConstraint("user_id", "skill_id", name="uq_user_offered_skill"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    proficiency_level = db.Column(db.String(30), nullable=False, default="Beginner")

    user = db.relationship("User", back_populates="offered_skills")
    skill = db.relationship("Skill", back_populates="offered_by")

    def __repr__(self) -> str:
        return (
            f"<UserOfferedSkill user_id={self.user_id} "
            f"skill_id={self.skill_id} level={self.proficiency_level!r}>"
        )


class UserWantedSkill(db.Model):
    """Skill a user wants to learn."""

    __tablename__ = "user_wanted_skills"
    __table_args__ = (
        db.UniqueConstraint("user_id", "skill_id", name="uq_user_wanted_skill"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user = db.relationship("User", back_populates="wanted_skills")
    skill = db.relationship("Skill", back_populates="wanted_by")

    def __repr__(self) -> str:
        return f"<UserWantedSkill user_id={self.user_id} skill_id={self.skill_id}>"
