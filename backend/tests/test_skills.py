"""Skill CRUD and the category catalogue: ownership, validation, pagination, CSRF."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.skill import Skill
from app.db.user import User
from tests.conftest import TRUSTED_ORIGIN
from tests.test_auth import LOGIN, PASSWORD, logged_in, register

SKILLS = "/api/v1/skills"
CATEGORIES = "/api/v1/categories"

VALID = {
    "name": "Python",
    "category": "technology",
    "current_level": "beginner",
    "target_level": "intermediate",
    "learning_goal": "Build a small API",
}


class Writer:
    """A signed-in client that attaches its CSRF token to unsafe requests."""

    def __init__(self, client: TestClient, csrf: str) -> None:
        self.client = client
        self.headers = {"X-CSRF-Token": csrf}

    def create(self, **overrides):
        return self.client.post(SKILLS, json={**VALID, **overrides}, headers=self.headers)

    def patch(self, skill_id: str, body):
        return self.client.patch(f"{SKILLS}/{skill_id}", json=body, headers=self.headers)

    def delete(self, skill_id: str):
        return self.client.delete(f"{SKILLS}/{skill_id}", headers=self.headers)


@pytest.fixture
def ayu(client: TestClient) -> Writer:
    return Writer(client, logged_in(client))


@pytest.fixture
def budi(api: FastAPI) -> Writer:
    other = TestClient(api, headers={"Origin": TRUSTED_ORIGIN})
    assert register(other, email="budi@example.com", name="Budi").status_code == 201
    response = other.post(LOGIN, json={"email": "budi@example.com", "password": PASSWORD})
    return Writer(other, response.json()["csrf_token"])


def field_errors(response) -> dict[str, list[str]]:
    assert response.status_code == 422, response.text
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    return body["field_errors"]


# Categories -----------------------------------------------------------------------------------


def test_categories_are_public_and_complete(api: FastAPI) -> None:
    response = TestClient(api).get(CATEGORIES)
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 11
    assert items[0] == {"key": "technology", "label": "Technology"}
    assert {item["key"] for item in items} >= {"arts-design", "spirituality", "sports"}
    assert "other" not in {item["key"] for item in items}


# Create ---------------------------------------------------------------------------------------


def test_create_returns_skill_with_defaults(ayu: Writer, db_factory: sessionmaker[Session]) -> None:
    response = ayu.create(name="  Python  ", learning_goal="  Build a small API ")
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {
        "id",
        "name",
        "category",
        "current_level",
        "target_level",
        "learning_goal",
        "deadline",
        "progress",
        "created_at",
        "updated_at",
    }
    assert body["name"] == "Python"
    assert body["learning_goal"] == "Build a small API"
    assert body["deadline"] is None
    assert body["progress"] == 0
    assert body["created_at"].endswith("Z")
    uuid.UUID(body["id"])

    with db_factory() as db:
        skill = db.scalars(select(Skill)).one()
        assert str(skill.id) == body["id"]
        assert skill.user_id == db.scalars(select(User.id)).one()


def test_create_accepts_deadline_and_progress(ayu: Writer) -> None:
    response = ayu.create(deadline="2020-02-29", progress=100)
    assert response.status_code == 201
    assert response.json()["deadline"] == "2020-02-29"  # a past date is allowed
    assert response.json()["progress"] == 100


def test_create_rejects_client_supplied_owner(ayu: Writer) -> None:
    errors = field_errors(ayu.create(user_id=str(uuid.uuid4())))
    assert "user_id" in errors


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "   "),
        ("name", "x" * 121),
        ("learning_goal", ""),
        ("learning_goal", "x" * 2001),
        ("category", "other"),
        ("category", "Technology"),
        ("current_level", "master"),
        ("target_level", None),
        ("progress", -1),
        ("progress", 101),
        ("progress", 25.5),
        ("progress", 25.0),
        ("progress", "25"),
        ("progress", True),
        ("progress", None),
        ("deadline", "2027-02-30"),
        ("deadline", "20270201"),
        ("deadline", "2027-02-01T00:00:00"),
        ("deadline", 1_800_000_000),
    ],
)
def test_create_rejects_invalid_field(ayu: Writer, field: str, value: object) -> None:
    errors = field_errors(ayu.create(**{field: value}))
    assert list(errors) == [field]


def test_create_limits_count_characters_after_trimming(ayu: Writer) -> None:
    response = ayu.create(name=f"  {'x' * 120}  ", learning_goal=" " + "y" * 2000 + " ")
    assert response.status_code == 201


@pytest.mark.parametrize(
    "field", ["name", "category", "current_level", "target_level", "learning_goal"]
)
def test_create_requires_field(ayu: Writer, field: str) -> None:
    body = {key: value for key, value in VALID.items() if key != field}
    response = ayu.client.post(SKILLS, json=body, headers=ayu.headers)
    assert field in field_errors(response)


def test_create_rejects_malformed_json(ayu: Writer) -> None:
    response = ayu.client.post(
        SKILLS,
        content=b'{"name": ',
        headers={**ayu.headers, "Content-Type": "application/json"},
    )
    assert "body" in field_errors(response)


def test_create_rejects_oversized_body(ayu: Writer) -> None:
    response = ayu.create(learning_goal="x" * 20_000)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


# Authentication, CSRF, and origin ---------------------------------------------------------------


def test_requests_without_session_are_unauthorized(client: TestClient) -> None:
    some_id = uuid.uuid4()
    for response in (
        client.get(SKILLS),
        client.post(SKILLS, json=VALID),
        client.get(f"{SKILLS}/{some_id}"),
        client.patch(f"{SKILLS}/{some_id}", json={"progress": 1}),
        client.delete(f"{SKILLS}/{some_id}"),
    ):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"


def test_writes_need_csrf_token(ayu: Writer, db_factory: sessionmaker[Session]) -> None:
    skill_id = ayu.create().json()["id"]
    bad = {"X-CSRF-Token": "wrong"}
    for response in (
        ayu.client.post(SKILLS, json=VALID),
        ayu.client.post(SKILLS, json=VALID, headers=bad),
        ayu.client.patch(f"{SKILLS}/{skill_id}", json={"progress": 50}, headers=bad),
        ayu.client.delete(f"{SKILLS}/{skill_id}", headers=bad),
    ):
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "forbidden"

    with db_factory() as db:
        skills = db.scalars(select(Skill)).all()
        assert len(skills) == 1
        assert skills[0].progress == 0


def test_writes_need_trusted_origin(ayu: Writer) -> None:
    skill_id = ayu.create().json()["id"]
    for origin in ("https://evil.example", None):
        headers = {**ayu.headers, "Origin": origin} if origin else dict(ayu.headers)
        if origin is None:
            ayu.client.headers.pop("Origin")
        assert ayu.client.post(SKILLS, json=VALID, headers=headers).status_code == 403
        assert ayu.client.delete(f"{SKILLS}/{skill_id}", headers=headers).status_code == 403
    assert ayu.client.get(f"{SKILLS}/{skill_id}").status_code == 200


# Read and list --------------------------------------------------------------------------------


def test_read_own_skill(ayu: Writer) -> None:
    created = ayu.create(deadline="2027-02-01").json()
    response = ayu.client.get(f"{SKILLS}/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_malformed_skill_id_is_rejected(ayu: Writer) -> None:
    assert "skill_id" in field_errors(ayu.client.get(f"{SKILLS}/not-a-uuid"))


def test_list_is_empty_for_new_user(ayu: Writer) -> None:
    response = ayu.client.get(SKILLS)
    assert response.status_code == 200
    assert response.json() == {"items": [], "page": 1, "page_size": 20, "total": 0}


def set_created_at(db_factory: sessionmaker[Session], stamps: dict[str, datetime]) -> None:
    with db_factory() as db:
        for skill_id, stamp in stamps.items():
            skill = db.get(Skill, uuid.UUID(skill_id))
            assert skill is not None
            skill.created_at = skill.updated_at = stamp
        db.commit()


def test_list_orders_newest_first_and_paginates(
    ayu: Writer, db_factory: sessionmaker[Session]
) -> None:
    start = datetime(2026, 12, 1, tzinfo=UTC)
    # Created in a shuffled order so the result cannot follow insertion order by accident.
    offsets = [2, 0, 4, 1, 3]
    ids = {ayu.create(name=f"Skill {offset}").json()["id"]: offset for offset in offsets}
    set_created_at(db_factory, {i: start + timedelta(hours=o) for i, o in ids.items()})

    first = ayu.client.get(SKILLS, params={"page": 1, "page_size": 2}).json()
    assert [item["name"] for item in first["items"]] == ["Skill 4", "Skill 3"]
    assert (first["page"], first["page_size"], first["total"]) == (1, 2, 5)

    second = ayu.client.get(SKILLS, params={"page": 2, "page_size": 2}).json()
    assert [item["name"] for item in second["items"]] == ["Skill 2", "Skill 1"]

    last = ayu.client.get(SKILLS, params={"page": 3, "page_size": 2}).json()
    assert [item["name"] for item in last["items"]] == ["Skill 0"]

    beyond = ayu.client.get(SKILLS, params={"page": 9, "page_size": 2})
    assert beyond.status_code == 200
    assert beyond.json()["items"] == []
    assert beyond.json()["total"] == 5


def test_list_orders_ties_by_id(ayu: Writer, db_factory: sessionmaker[Session]) -> None:
    ids = [ayu.create(name=f"Tie {index}").json()["id"] for index in range(4)]
    set_created_at(db_factory, dict.fromkeys(ids, datetime(2026, 12, 1, tzinfo=UTC)))
    listed = [item["id"] for item in ayu.client.get(SKILLS).json()["items"]]
    assert listed == sorted(ids, key=uuid.UUID, reverse=True)


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page": "abc"},
        {"page_size": 0},
        {"page_size": 101},
        {"page_size": "1.5"},
    ],
)
def test_list_rejects_invalid_pagination(ayu: Writer, params: dict[str, object]) -> None:
    assert set(field_errors(ayu.client.get(SKILLS, params=params))) == set(params)


def test_list_accepts_maximum_page_size(ayu: Writer) -> None:
    response = ayu.client.get(SKILLS, params={"page_size": 100})
    assert response.status_code == 200
    assert response.json()["page_size"] == 100


# Update ---------------------------------------------------------------------------------------


def test_patch_changes_only_supplied_fields(ayu: Writer, db_factory: sessionmaker[Session]) -> None:
    skill_id = ayu.create(deadline="2027-02-01").json()["id"]
    set_created_at(db_factory, {skill_id: datetime(2026, 1, 1, tzinfo=UTC)})
    created = ayu.client.get(f"{SKILLS}/{skill_id}").json()

    response = ayu.patch(created["id"], {"progress": 40, "name": "  Python 3  "})
    assert response.status_code == 200
    body = response.json()
    assert body["progress"] == 40
    assert body["name"] == "Python 3"
    # Progress never changes the proficiency levels, and omitted fields stay as they were.
    for field in ("category", "current_level", "target_level", "learning_goal", "deadline"):
        assert body[field] == created[field]
    assert body["created_at"] == created["created_at"]
    assert created["created_at"] == created["updated_at"] == "2026-01-01T00:00:00Z"
    assert body["updated_at"] > created["updated_at"]


def test_patch_null_deadline_clears_it(ayu: Writer) -> None:
    created = ayu.create(deadline="2027-02-01").json()
    response = ayu.patch(created["id"], {"deadline": None})
    assert response.status_code == 200
    assert response.json()["deadline"] is None
    assert ayu.client.get(f"{SKILLS}/{created['id']}").json()["deadline"] is None


def test_patch_every_field(ayu: Writer) -> None:
    created = ayu.create().json()
    changes = {
        "name": "Spanish",
        "category": "languages",
        "current_level": "advanced",
        "target_level": "expert",
        "learning_goal": "Hold a conversation",
        "deadline": "2028-01-31",
        "progress": 100,
    }
    body = ayu.patch(created["id"], changes).json()
    assert {field: body[field] for field in changes} == changes


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "body"),
        ({"owner": "x"}, "owner"),
        ({"name": None}, "name"),
        ({"progress": None}, "progress"),
        ({"category": None}, "category"),
        ({"name": " "}, "name"),
        ({"progress": "50"}, "progress"),
        ({"category": "other"}, "category"),
        ({"deadline": "tomorrow"}, "deadline"),
    ],
)
def test_patch_rejects_invalid_body(ayu: Writer, body: dict[str, object], field: str) -> None:
    created = ayu.create().json()
    assert field in field_errors(ayu.patch(created["id"], body))
    assert ayu.client.get(f"{SKILLS}/{created['id']}").json() == created


# Delete ---------------------------------------------------------------------------------------


def test_delete_is_permanent(ayu: Writer, db_factory: sessionmaker[Session]) -> None:
    skill_id = ayu.create().json()["id"]
    response = ayu.delete(skill_id)
    assert response.status_code == 204
    assert response.content == b""
    assert ayu.client.get(f"{SKILLS}/{skill_id}").status_code == 404
    assert ayu.delete(skill_id).status_code == 404  # repeated deletion
    with db_factory() as db:
        assert db.scalars(select(Skill)).all() == []


# Ownership ------------------------------------------------------------------------------------


def test_other_users_skills_are_invisible(
    ayu: Writer, budi: Writer, db_factory: sessionmaker[Session]
) -> None:
    mine = ayu.create(name="Ayu's skill").json()
    assert budi.create(name="Budi's skill").status_code == 201

    assert [item["name"] for item in ayu.client.get(SKILLS).json()["items"]] == ["Ayu's skill"]
    assert budi.client.get(SKILLS).json()["total"] == 1

    missing = budi.client.get(f"{SKILLS}/{uuid.uuid4()}")
    for response in (
        budi.client.get(f"{SKILLS}/{mine['id']}"),
        budi.patch(mine["id"], {"progress": 99}),
        budi.delete(mine["id"]),
    ):
        # Same response as a skill that does not exist: nothing is disclosed.
        assert response.status_code == 404
        assert response.json() == missing.json()

    assert ayu.client.get(f"{SKILLS}/{mine['id']}").json() == mine
    with db_factory() as db:
        assert db.scalar(select(Skill).where(Skill.id == uuid.UUID(mine["id"]))) is not None


def test_skill_requests_refresh_the_session(ayu: Writer) -> None:
    response = ayu.client.get(SKILLS)
    assert "skilltrack_session=" in response.headers.get("set-cookie", "")
