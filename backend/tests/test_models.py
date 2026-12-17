"""Domain model rules enforced by the database: UTC timestamps, skill constraints, cascades."""

import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session, sessionmaker

from app.db.skill import Skill
from app.db.user import User, UserSession


def make_user(db: Session) -> User:
    user = User(
        name="Ayu", email="a@example.com", normalized_email="a@example.com", password_hash="h"
    )
    db.add(user)
    db.commit()
    return user


def make_skill(user: User, **overrides: object) -> Skill:
    values: dict[str, object] = {
        "user_id": user.id,
        "name": "Python",
        "category": "technology",
        "current_level": "beginner",
        "target_level": "intermediate",
        "learning_goal": "Build a small API",
    }
    values.update(overrides)
    return Skill(**values)


def test_timestamps_round_trip_as_aware_utc(db_factory: sessionmaker[Session]) -> None:
    jakarta = timezone(timedelta(hours=7))
    with db_factory() as db:
        user = make_user(db)
        record = UserSession(
            user_id=user.id,
            token_hash="a" * 64,
            expires_at=datetime(2027, 1, 1, 7, 0, tzinfo=jakarta),
        )
        db.add(record)
        db.commit()
        record_id = record.id
    with db_factory() as db:
        stored = db.get(UserSession, record_id)
        assert stored is not None
        assert stored.expires_at == datetime(2027, 1, 1, 0, 0, tzinfo=UTC)
        assert stored.expires_at.tzinfo is UTC
        assert stored.created_at.tzinfo is UTC


def test_naive_datetimes_are_rejected(db_factory: sessionmaker[Session]) -> None:
    with db_factory() as db:
        user = make_user(db)
        db.add(UserSession(user_id=user.id, token_hash="b" * 64, expires_at=datetime(2027, 1, 1)))
        with pytest.raises(StatementError):
            db.commit()


def test_skill_defaults_and_ownership(db_factory: sessionmaker[Session]) -> None:
    with db_factory() as db:
        user = make_user(db)
        db.add(make_skill(user))
        db.commit()
        skill = db.scalars(select(Skill)).one()
        assert skill.progress == 0
        assert isinstance(skill.id, uuid.UUID)
        assert skill.deadline is None


@pytest.mark.parametrize(
    "overrides",
    [{"progress": 101}, {"progress": -1}, {"current_level": "guru"}, {"target_level": "novice"}],
)
def test_skill_check_constraints(db_factory: sessionmaker[Session], overrides) -> None:
    with db_factory() as db:
        user = make_user(db)
        db.add(make_skill(user, **overrides))
        with pytest.raises(IntegrityError):
            db.commit()


def test_skill_requires_existing_user(db_factory: sessionmaker[Session]) -> None:
    with db_factory() as db:
        db.add(make_skill(User(id=uuid.uuid4())))
        with pytest.raises(IntegrityError):
            db.commit()


def test_duplicate_normalized_email_is_rejected(db_factory: sessionmaker[Session]) -> None:
    with db_factory() as db:
        make_user(db)
        db.add(
            User(
                name="B", email="A@example.com", normalized_email="a@example.com", password_hash="h"
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()


def test_deleting_user_cascades_to_skills(db_factory: sessionmaker[Session]) -> None:
    with db_factory() as db:
        user = make_user(db)
        db.add(make_skill(user))
        db.commit()
        db.delete(user)
        db.commit()
        assert db.scalars(select(Skill)).all() == []
