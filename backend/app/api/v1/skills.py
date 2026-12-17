"""Skill CRUD (API specification section 5). Search and category filtering arrive later."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.deps import Authenticated, AuthenticatedWrite, DbSession
from app.schemas.skill import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    SkillCreate,
    SkillOut,
    SkillPage,
    SkillUpdate,
)
from app.services import skills as skill_service

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=SkillPage)
def list_skills(
    session: Authenticated,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
) -> SkillPage:
    items, total = skill_service.list_skills(db, session.user, page=page, page_size=page_size)
    return SkillPage(
        items=[SkillOut.model_validate(skill) for skill in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SkillOut)
def create_skill(body: SkillCreate, session: AuthenticatedWrite, db: DbSession) -> SkillOut:
    skill = skill_service.create_skill(db, session.user, body.model_dump())
    return SkillOut.model_validate(skill)


@router.get("/{skill_id}", response_model=SkillOut)
def read_skill(skill_id: uuid.UUID, session: Authenticated, db: DbSession) -> SkillOut:
    return SkillOut.model_validate(skill_service.get_owned_skill(db, session.user, skill_id))


@router.patch("/{skill_id}", response_model=SkillOut)
def update_skill(
    skill_id: uuid.UUID, body: SkillUpdate, session: AuthenticatedWrite, db: DbSession
) -> SkillOut:
    skill = skill_service.update_skill(db, session.user, skill_id, body.changes())
    return SkillOut.model_validate(skill)


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(skill_id: uuid.UUID, session: AuthenticatedWrite, db: DbSession) -> Response:
    skill_service.delete_skill(db, session.user, skill_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
