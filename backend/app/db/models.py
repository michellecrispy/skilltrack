"""ORM model registry.

Import every model module here so `Base.metadata` is complete for Alembic autogenerate.
"""

from app.db.base import Base
from app.db.skill import Skill
from app.db.user import User, UserSession

__all__ = ["Base", "Skill", "User", "UserSession"]
