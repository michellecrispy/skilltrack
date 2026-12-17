"""The fixed built-in category catalogue (API specification section 4, DEC on categories).

Skills store the stable key; labels may change without rewriting skill records.
"""

CATEGORIES: tuple[tuple[str, str], ...] = (
    ("technology", "Technology"),
    ("languages", "Languages"),
    ("arts-design", "Arts and Design"),
    ("business-finance", "Business and Finance"),
    ("communication", "Communication"),
    ("education-academics", "Education and Academics"),
    ("health-fitness", "Health and Fitness"),
    ("sports", "Sports"),
    ("culture-humanities", "Culture and Humanities"),
    ("personal-development", "Personal Development"),
    ("spirituality", "Spirituality"),
)

CATEGORY_KEYS: frozenset[str] = frozenset(key for key, _label in CATEGORIES)
