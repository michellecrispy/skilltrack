from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.db import session as db_session
from app.db.session import check_database_connection, create_db_engine, get_db


def test_check_database_connection_with_sqlite_file(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'check.db'}")
    try:
        assert check_database_connection(engine) == "sqlite"
    finally:
        engine.dispose()


def test_check_database_connection_reports_failure(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'missing-dir' / 'x.db'}")
    with pytest.raises(OperationalError):
        check_database_connection(engine)


def test_sqlite_foreign_keys_are_enforced(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'fk.db'}")
    try:
        with engine.begin() as conn:
            assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
            conn.execute(text("CREATE TABLE parent (id INTEGER PRIMARY KEY)"))
            conn.execute(
                text(
                    "CREATE TABLE child "
                    "(id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parent(id))"
                )
            )
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.execute(text("INSERT INTO child (id, parent_id) VALUES (1, 999)"))
    finally:
        engine.dispose()


def test_get_db_yields_working_session_and_closes_it() -> None:
    generator = get_db()
    session = next(generator)
    assert session.execute(text("SELECT 1")).scalar_one() == 1
    generator.close()
    assert not session.in_transaction()


def test_get_db_rolls_back_on_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'rollback.db'}")
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(db_session, "get_sessionmaker", lambda: factory)
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE item (id INTEGER PRIMARY KEY)"))

    generator = get_db()
    session = next(generator)
    session.execute(text("INSERT INTO item (id) VALUES (1)"))
    with pytest.raises(RuntimeError):
        generator.throw(RuntimeError("request failed"))

    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM item")).scalar_one() == 0
    engine.dispose()
