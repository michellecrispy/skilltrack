"""Skill records owned by a user (data model section 3).

The table is created with the other domain tables; the skill API arrives in a later sub-phase.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime, utcnow

SKILL_NAME_MAX_LENGTH = 120
LEARNING_GOAL_MAX_LENGTH = 2000
PROFICIENCY_LEVELS = ("beginner", "intermediate", "advanced", "expert")

_LEVELS_SQL = ", ".join(f"'{level}'" for level in PROFICIENCY_LEVELS)


class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (
        CheckConstraint("progress >= 0 AND progress <= 100", name="progress_range"),
        CheckConstraint(f"current_level IN ({_LEVELS_SQL})", name="current_level_valid"),
        CheckConstraint(f"target_level IN ({_LEVELS_SQL})", name="target_level_valid"),
        Index("ix_skills_user_id_category", "user_id", "category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(SKILL_NAME_MAX_LENGTH))
    # Stable built-in category key, validated by the backend against the fixed catalogue.
    category: Mapped[str] = mapped_column(String(64))
    current_level: Mapped[str] = mapped_column(String(16))
    target_level: Mapped[str] = mapped_column(String(16))
    learning_goal: Mapped[str] = mapped_column(Text)
    deadline: Mapped[date | None] = mapped_column(Date)
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
