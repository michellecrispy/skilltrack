from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from alembic import command
from app.db.session import create_db_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]


def alembic_config(database_url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", database_url)
    config.attributes["configure_logger"] = False
    return config


def test_single_migration_head() -> None:
    script = ScriptDirectory.from_config(alembic_config("sqlite://"))
    assert len(script.get_heads()) == 1


def test_upgrade_and_downgrade_round_trip(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'migrate.db'}"
    config = alembic_config(url)
    head = ScriptDirectory.from_config(config).get_current_head()

    command.upgrade(config, "head")
    engine = create_db_engine(url)
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert version == head

        command.downgrade(config, "base")
        with engine.connect() as conn:
            remaining = conn.execute(text("SELECT COUNT(*) FROM alembic_version")).scalar_one()
        assert remaining == 0

        command.upgrade(config, "head")
        assert "alembic_version" in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_models_match_migrations(tmp_path: Path) -> None:
    """Autogenerate must find no differences after upgrading to head."""
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    import app.db.models  # noqa: F401 - registers every table
    from app.db.base import Base

    url = f"sqlite:///{tmp_path / 'drift.db'}"
    command.upgrade(alembic_config(url), "head")
    engine = create_db_engine(url)
    try:
        with engine.connect() as conn:
            diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
        assert diff == []
    finally:
        engine.dispose()


def test_head_creates_domain_tables_with_constraints(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'domain.db'}"
    command.upgrade(alembic_config(url), "head")
    engine = create_db_engine(url)
    try:
        inspector = inspect(engine)
        assert {"users", "user_sessions", "skills"} <= set(inspector.get_table_names())
        assert inspector.get_unique_constraints("users")[0]["column_names"] == ["normalized_email"]
        assert inspector.get_unique_constraints("user_sessions")[0]["column_names"] == [
            "token_hash"
        ]
        session_fks = inspector.get_foreign_keys("user_sessions")
        assert session_fks[0]["options"].get("ondelete") == "CASCADE"
        skill_indexes = {index["name"] for index in inspector.get_indexes("skills")}
        assert {"ix_skills_user_id", "ix_skills_user_id_category"} <= skill_indexes
        checks = {check["name"] for check in inspector.get_check_constraints("skills")}
        assert {
            "ck_skills_progress_range",
            "ck_skills_current_level_valid",
            "ck_skills_target_level_valid",
        } <= checks
    finally:
        engine.dispose()
