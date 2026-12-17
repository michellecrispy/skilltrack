"""Test defaults: never depend on a developer's local `.env` or database file."""

# ruff: noqa: E402 - environment defaults must be set before the app modules are imported.

import os

os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-only-session-secret-not-for-real-use"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"


from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

import app.db.models  # noqa: F401 - registers every table on Base.metadata
from app.core.config import Settings
from app.db.base import Base
from app.db.session import create_db_engine, get_db
from app.main import create_app

TRUSTED_ORIGIN = "http://localhost:5173"


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, frontend_origins=[TRUSTED_ORIGIN])


@pytest.fixture
def api(settings: Settings, db_factory: sessionmaker[Session]) -> FastAPI:
    application = create_app(settings)

    def override_get_db() -> Iterator[Session]:
        session = db_factory()
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[get_db] = override_get_db
    return application


@pytest.fixture
def client(api: FastAPI) -> Iterator[TestClient]:
    with TestClient(api, headers={"Origin": TRUSTED_ORIGIN}) as test_client:
        yield test_client
