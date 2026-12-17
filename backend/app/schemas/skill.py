"""Request and response bodies for `/api/v1/skills` and `/api/v1/categories`
(API specification sections 4, 5, 7, and 10)."""

import re
import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.core.categories import CATEGORY_KEYS
from app.db.skill import LEARNING_GOAL_MAX_LENGTH, SKILL_NAME_MAX_LENGTH

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _non_blank(value: str) -> str:
    if not value:
        raise PydanticCustomError("blank", "Must not be empty.")
    return value


def _known_category(value: str) -> str:
    if value not in CATEGORY_KEYS:
        raise PydanticCustomError("category", "Must be one of the built-in category keys.")
    return value


def _strict_progress(value: Any) -> int:
    # Booleans, fractions, and numeric strings are rejected, not coerced.
    if type(value) is not int or not 0 <= value <= 100:
        raise PydanticCustomError("progress", "Must be an integer between 0 and 100.")
    return value


def _iso_date(value: Any) -> Any:
    # Only `YYYY-MM-DD` strings (or null); no timestamps, datetimes, or compact forms.
    if value is None:
        return None
    if not isinstance(value, str) or not _ISO_DATE.fullmatch(value):
        raise PydanticCustomError("date", "Must be a date in YYYY-MM-DD format or null.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise PydanticCustomError("date", "Must be a valid calendar date.") from None


SkillName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=SKILL_NAME_MAX_LENGTH),
    AfterValidator(_non_blank),
]
LearningGoal = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=LEARNING_GOAL_MAX_LENGTH),
    AfterValidator(_non_blank),
]
CategoryKey = Annotated[str, AfterValidator(_known_category)]
Level = Literal["beginner", "intermediate", "advanced", "expert"]
Deadline = Annotated[date | None, BeforeValidator(_iso_date)]
Progress = Annotated[int, BeforeValidator(_strict_progress)]


class StrictRequest(BaseModel):
    # Unknown fields are rejected (API specification section 10).
    model_config = ConfigDict(extra="forbid")


class SkillCreate(StrictRequest):
    name: SkillName
    category: CategoryKey
    current_level: Level
    target_level: Level
    learning_goal: LearningGoal
    deadline: Deadline = None
    progress: Progress = 0


class SkillUpdate(StrictRequest):
    """Any non-empty subset of editable fields. Only `deadline` may be set to null."""

    name: SkillName | None = None
    category: CategoryKey | None = None
    current_level: Level | None = None
    target_level: Level | None = None
    learning_goal: LearningGoal | None = None
    deadline: Deadline = None
    progress: Progress | None = None

    @field_validator(
        "name",
        "category",
        "current_level",
        "target_level",
        "learning_goal",
        "progress",
        mode="before",
    )
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        if value is None:
            raise PydanticCustomError("not_null", "Must not be null.")
        return value

    @model_validator(mode="after")
    def _not_empty(self) -> "SkillUpdate":
        if not self.model_fields_set:
            raise PydanticCustomError("empty_patch", "Provide at least one field to update.")
        return self

    def changes(self) -> dict[str, Any]:
        """Only the fields the client sent, so omitted fields stay unchanged."""
        return {field: getattr(self, field) for field in self.model_fields_set}


class SkillOut(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    current_level: str
    target_level: str
    learning_goal: str
    deadline: date | None
    progress: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SkillPage(BaseModel):
    items: list[SkillOut]
    page: int
    page_size: int
    total: int


class Category(BaseModel):
    key: str
    label: str


class CategoryList(BaseModel):
    items: list[Category]
