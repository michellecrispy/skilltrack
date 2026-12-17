"""Skill persistence. Every query is scoped to the owning user (API specification section 9)."""

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.db.skill import Skill
from app.db.user import User

NOT_FOUND_MESSAGE = "Skill not found."


def create_skill(db: Session, owner: User, fields: dict[str, Any]) -> Skill:
    skill = Skill(user_id=owner.id, **fields)
    db.add(skill)
    db.commit()
    return skill


def list_skills(db: Session, owner: User, *, page: int, page_size: int) -> tuple[list[Skill], int]:
    owned = Skill.user_id == owner.id
    total = db.scalar(select(func.count()).select_from(Skill).where(owned)) or 0
    items = db.scalars(
        select(Skill)
        .where(owned)
        # Newest first; `id` breaks ties so pagination is deterministic.
        .order_by(Skill.created_at.desc(), Skill.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def get_owned_skill(db: Session, owner: User, skill_id: uuid.UUID) -> Skill:
    """Missing and non-owned skills give the same 404, so other users' records stay hidden."""
    skill = db.scalar(select(Skill).where(Skill.id == skill_id, Skill.user_id == owner.id))
    if skill is None:
        raise ApiError(404, message=NOT_FOUND_MESSAGE)
    return skill


def update_skill(db: Session, owner: User, skill_id: uuid.UUID, changes: dict[str, Any]) -> Skill:
    skill = get_owned_skill(db, owner, skill_id)
    for field, value in changes.items():
        setattr(skill, field, value)
    db.commit()
    return skill


def delete_skill(db: Session, owner: User, skill_id: uuid.UUID) -> None:
    db.delete(get_owned_skill(db, owner, skill_id))
    db.commit()
