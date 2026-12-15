"""ORM model registry.

Import every model module here so `Base.metadata` is complete for Alembic autogenerate.
Domain models (users, sessions, skills) are added in Phase 5.
"""

from app.db.base import Base

__all__ = ["Base"]
