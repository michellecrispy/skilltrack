"""Command-line database connectivity check: `python -m app.db.check`."""

import sys

from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.db.session import check_database_connection


def main() -> int:
    url = make_url(get_settings().database_url)
    try:
        dialect = check_database_connection()
    except Exception as exc:  # noqa: BLE001 - report any driver failure to the operator
        print(f"Database connection FAILED ({url.render_as_string(hide_password=True)}): {exc}")
        return 1
    print(
        f"Database connection OK: dialect={dialect} url={url.render_as_string(hide_password=True)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
