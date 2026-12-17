"""The fixed category catalogue (API specification section 4). Public: no user data."""

from fastapi import APIRouter

from app.core.categories import CATEGORIES
from app.schemas.skill import Category, CategoryList

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=CategoryList)
def list_categories() -> CategoryList:
    return CategoryList(items=[Category(key=key, label=label) for key, label in CATEGORIES])
